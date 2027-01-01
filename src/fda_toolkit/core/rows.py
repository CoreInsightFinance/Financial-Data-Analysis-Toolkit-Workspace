"""Row selection and cleaning utilities."""

from __future__ import annotations

from collections.abc import Callable, Iterable

import pandas as pd

from fda_toolkit.registry import register_function
from fda_toolkit.utils.logging import audit_log


def _require_columns(df: pd.DataFrame, columns: Iterable[str]) -> list[str]:
    selected = list(columns)
    missing = [column for column in selected if column not in df.columns]
    if missing:
        raise ValueError(f"Columns not found: {missing}")
    return selected


def _missing_mask(df: pd.DataFrame) -> pd.DataFrame:
    return df.isna() | df.astype("string").apply(lambda column: column.str.strip().eq(""))


def _finish(name: str, before: tuple[int, int], result: pd.DataFrame) -> pd.DataFrame:
    audit_log(name, before=before, after=result.shape)
    return result


@register_function(name="drop_empty_rows", category="Data Quality", module="core.rows")
def drop_empty_rows(df: pd.DataFrame, copy: bool = True) -> pd.DataFrame:
    """Remove rows containing no nonblank values."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    result = df.copy() if copy else df
    result.drop(index=result.index[_missing_mask(result).all(axis=1)], inplace=True)
    return _finish("drop_empty_rows", df.shape, result)


@register_function(name="drop_sparse_rows", category="Data Quality", module="core.rows")
def drop_sparse_rows(df: pd.DataFrame, threshold: float = 0.9, copy: bool = True) -> pd.DataFrame:
    """Remove rows whose missing-value proportion meets or exceeds a threshold."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")
    result = df.copy() if copy else df
    result.drop(index=result.index[_missing_mask(result).mean(axis=1) >= threshold], inplace=True)
    return _finish("drop_sparse_rows", df.shape, result)


@register_function(name="drop_missing_required", category="Data Quality", module="core.rows")
def drop_missing_required(
    df: pd.DataFrame,
    columns: Iterable[str],
    how: str = "any",
    copy: bool = True,
) -> pd.DataFrame:
    """Remove rows with blank values in required columns."""
    selected = _require_columns(df, columns)
    if how not in {"any", "all"}:
        raise ValueError("how must be 'any' or 'all'")
    result = df.copy() if copy else df
    missing = _missing_mask(result[selected])
    mask = missing.any(axis=1) if how == "any" else missing.all(axis=1)
    result.drop(index=result.index[mask], inplace=True)
    return _finish("drop_missing_required", df.shape, result)


@register_function(name="filter_rows", category="Data Quality", module="core.rows")
def filter_rows(
    df: pd.DataFrame,
    condition: pd.Series | Callable[[pd.DataFrame], pd.Series],
    keep: bool = True,
    copy: bool = True,
) -> pd.DataFrame:
    """Keep or remove rows selected by a boolean mask or callable condition."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    mask = condition(df) if callable(condition) else condition
    if not isinstance(mask, pd.Series) or not pd.api.types.is_bool_dtype(mask.dtype):
        raise TypeError("condition must produce a boolean pandas Series")
    mask = mask.reindex(df.index)
    if mask.isna().any():
        raise ValueError("condition must align with the DataFrame index")
    result = df.loc[mask if keep else ~mask]
    if copy:
        result = result.copy()
    return _finish("filter_rows", df.shape, result)


@register_function(name="promote_header_row", category="Data Quality", module="core.rows")
def promote_header_row(
    df: pd.DataFrame,
    row: int | None = None,
    search_rows: int = 20,
) -> pd.DataFrame:
    """Turn a data row into the column headers and drop everything above it.

    Load the file with ``header=None`` first, so that no row is lost.

    Args:
        df: Raw DataFrame with the real headers sitting inside the data.
        row: Header position, counted from 0. If None, the fullest row within
            the first ``search_rows`` rows is used (the earliest one on a tie).
        search_rows: Number of rows to search when ``row`` is None.

    Returns:
        A new DataFrame with the promoted headers and a fresh index.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    if df.empty:
        raise ValueError("Cannot promote a header row from an empty DataFrame")
    if row is None:
        if search_rows < 1:
            raise ValueError("search_rows must be at least 1")
        # Title and note rows fill only a cell or two, while the header row fills
        # most of them, so the fullest row is the best candidate.
        filled = (~_missing_mask(df.head(search_rows))).sum(axis=1)
        row = int(filled.to_numpy().argmax())
    elif not 0 <= row < len(df):
        raise ValueError(f"row must be between 0 and {len(df) - 1}")

    # Blank header cells get a positional name, so no column ends up called "nan".
    blank = _missing_mask(df.iloc[[row]]).iloc[0].tolist()
    headers = [
        f"unnamed_{position}" if is_blank else str(value).strip()
        for position, (value, is_blank) in enumerate(zip(df.iloc[row].tolist(), blank, strict=True))
    ]
    result = df.iloc[row + 1 :].reset_index(drop=True)
    result.columns = pd.Index(headers)
    # Text headers force numeric columns to load as object, so restore their types.
    return _finish("promote_header_row", df.shape, result.infer_objects())


@register_function(name="combine_header_rows", category="Data Quality", module="core.rows")
def combine_header_rows(
    df: pd.DataFrame,
    first_row: int = 0,
    n_rows: int = 2,
    separator: str = "_",
    fill_groups: bool = True,
) -> pd.DataFrame:
    """Join stacked header rows into one header and drop everything above the data.

    Load the file with ``header=None`` first. "January" above "Budget" and
    "Actual" becomes "January_Budget" and "January_Actual".

    Args:
        df: Raw DataFrame with the header rows sitting inside the data.
        first_row: Position of the top header row, counted from 0.
        n_rows: Number of stacked header rows.
        separator: Text placed between the joined labels.
        fill_groups: Carry a group label across the blank cells to its right, as
            merged Excel cells need. A column with a blank group cell, such as a
            final "Total", also takes the label on its left; use False to stop this.

    Returns:
        A new DataFrame with one header per column and a fresh index.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    if n_rows < 2:
        raise ValueError("n_rows must be at least 2; use promote_header_row for one row")
    if first_row < 0 or first_row + n_rows > len(df):
        raise ValueError("The header rows must sit inside the DataFrame")

    block = df.iloc[first_row : first_row + n_rows]
    blank = _missing_mask(block).to_numpy()
    groups: list[str | None] = [None] * (n_rows - 1)
    headers = []
    for position in range(df.shape[1]):
        labels = [
            None if blank[level, position] else str(block.iat[level, position]).strip()
            for level in range(n_rows)
        ]
        for level in range(n_rows - 1):
            if labels[level] is not None:
                # A new outer group ends the inner groups that belonged to the old one.
                groups[level:] = [labels[level]] + [None] * (n_rows - 2 - level)
            elif fill_groups and labels[-1] is not None:
                labels[level] = groups[level]
        if labels[-1] is None:
            # A label with nothing beneath it ("Cost centre" merged downwards) is a
            # complete header, not a group, so it must not spread to the right.
            groups = [None] * (n_rows - 1)
        headers.append(separator.join(x for x in labels if x) or f"unnamed_{position}")

    result = df.iloc[first_row + n_rows :].reset_index(drop=True)
    result.columns = pd.Index(headers)
    return _finish("combine_header_rows", df.shape, result.infer_objects())


@register_function(name="fill_down_labels", category="Data Quality", module="core.rows")
def fill_down_labels(
    df: pd.DataFrame, columns: str | Iterable[str], copy: bool = True
) -> pd.DataFrame:
    """Repeat labels down the blank cells left by merged or grouped Excel rows.

    List nested columns from outermost to innermost, such as region then
    department: a department label never carries over into a new region. Fill
    unrelated columns in separate calls. Remove blank and total rows first,
    otherwise they also take the label above them.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    selected = _require_columns(df, [columns] if isinstance(columns, str) else columns)
    result = df.copy() if copy else df
    blank = _missing_mask(result[selected])
    group_changed = pd.Series(False, index=range(len(result)))
    for column in selected:
        labels = result[column].mask(blank[column])
        filled = labels.groupby(group_changed.cumsum().to_numpy()).ffill()
        result[column] = filled
        # Where this label changes, inner columns must start afresh.
        group_changed |= pd.Series(pd.factorize(filled)[0]).diff().fillna(0).ne(0)
    return _finish("fill_down_labels", df.shape, result)


@register_function(name="cut_rows_after", category="Data Quality", module="core.rows")
def cut_rows_after(
    df: pd.DataFrame,
    markers: str | Iterable[str] = ("note", "notes", "source", "sources"),
    columns: str | Iterable[str] | None = None,
    copy: bool = True,
) -> pd.DataFrame:
    """Drop the first marker row, such as "Notes", and everything below it.

    A cell matches when it equals a marker or starts with the marker and a colon
    ("Source: ONS"), ignoring case. "Notes receivable" does not match, so real
    account names are safe. Only the first column is searched unless ``columns``
    is given. Without a match, all rows are kept.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    marker_list = [markers] if isinstance(markers, str) else list(markers)
    normalized = {str(marker).strip().rstrip(":").strip().casefold() for marker in marker_list}
    if not normalized or "" in normalized:
        raise ValueError("markers must contain at least one nonblank label")
    if columns is None:
        searched = df.iloc[:, :1]
    else:
        searched = df[_require_columns(df, [columns] if isinstance(columns, str) else columns)]
    # Comparing only the text before a colon covers "Notes", "Notes:" and "Source: ONS".
    matches = searched.astype("string").apply(
        lambda column: column.str.split(":").str[0].str.strip().str.casefold().isin(normalized)
    )
    found = matches.any(axis=1).to_numpy(dtype=bool)
    result = df.iloc[: int(found.argmax())] if found.any() else df
    if copy:
        result = result.copy()
    return _finish("cut_rows_after", df.shape, result)


@register_function(name="remove_repeated_headers", category="Data Quality", module="core.rows")
def remove_repeated_headers(df: pd.DataFrame, copy: bool = True) -> pd.DataFrame:
    """Remove rows whose values repeat their corresponding column names."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    result = df.copy() if copy else df
    values = result.astype("string").apply(lambda column: column.str.strip().str.casefold())
    headers = pd.Series(
        [str(column).strip().casefold() for column in result.columns], index=result.columns
    )
    repeated = values.eq(headers, axis="columns").all(axis=1)
    result.drop(index=result.index[repeated], inplace=True)
    return _finish("remove_repeated_headers", df.shape, result)


@register_function(name="remove_summary_rows", category="Data Quality", module="core.rows")
def remove_summary_rows(
    df: pd.DataFrame,
    labels: Iterable[str] = ("total", "subtotal", "grand total"),
    columns: Iterable[str] | None = None,
    copy: bool = True,
) -> pd.DataFrame:
    """Remove spreadsheet summary rows identified by exact text labels."""
    selected = list(df.columns) if columns is None else _require_columns(df, columns)
    normalized_labels = {str(label).strip().casefold() for label in labels}
    result = df.copy() if copy else df
    matches = (
        result[selected]
        .astype("string")
        .apply(lambda column: column.str.strip().str.casefold().isin(normalized_labels))
    )
    result.drop(index=result.index[matches.any(axis=1)], inplace=True)
    return _finish("remove_summary_rows", df.shape, result)


@register_function(name="trim_leading_trailing_rows", category="Data Quality", module="core.rows")
def trim_leading_trailing_rows(df: pd.DataFrame, copy: bool = True) -> pd.DataFrame:
    """Remove blank rows before the first and after the last populated row."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")
    populated = ~_missing_mask(df).all(axis=1)
    if not populated.any():
        result = df.iloc[0:0]
    else:
        positions = populated.to_numpy().nonzero()[0]
        result = df.iloc[positions[0] : positions[-1] + 1]
    if copy:
        result = result.copy()
    return _finish("trim_leading_trailing_rows", df.shape, result)


@register_function(name="filter_by_date_range", category="Data Quality", module="core.rows")
def filter_by_date_range(
    df: pd.DataFrame,
    column: str,
    start: str | pd.Timestamp | None = None,
    end: str | pd.Timestamp | None = None,
    inclusive: str = "both",
    copy: bool = True,
) -> pd.DataFrame:
    """Keep rows whose date value falls within an inclusive reporting period."""
    _require_columns(df, [column])
    if start is None and end is None:
        raise ValueError("start or end must be provided")
    dates = pd.to_datetime(df[column], errors="coerce")
    mask = dates.notna()
    if start is not None:
        start_date = pd.Timestamp(start)
        mask &= dates.ge(start_date) if inclusive in {"both", "left"} else dates.gt(start_date)
    if end is not None:
        end_date = pd.Timestamp(end)
        mask &= dates.le(end_date) if inclusive in {"both", "right"} else dates.lt(end_date)
    if inclusive not in {"both", "left", "right", "neither"}:
        raise ValueError("inclusive must be 'both', 'left', 'right', or 'neither'")
    result = df.loc[mask]
    if copy:
        result = result.copy()
    return _finish("filter_by_date_range", df.shape, result)


@register_function(name="filter_by_value_range", category="Data Quality", module="core.rows")
def filter_by_value_range(
    df: pd.DataFrame,
    column: str,
    minimum: float | None = None,
    maximum: float | None = None,
    inclusive: str = "both",
    copy: bool = True,
) -> pd.DataFrame:
    """Keep rows whose numeric value falls within a specified range."""
    _require_columns(df, [column])
    if minimum is None and maximum is None:
        raise ValueError("minimum or maximum must be provided")
    if inclusive not in {"both", "left", "right", "neither"}:
        raise ValueError("inclusive must be 'both', 'left', 'right', or 'neither'")
    values = pd.to_numeric(df[column], errors="coerce")
    mask = values.notna()
    if minimum is not None:
        mask &= values.ge(minimum) if inclusive in {"both", "left"} else values.gt(minimum)
    if maximum is not None:
        mask &= values.le(maximum) if inclusive in {"both", "right"} else values.lt(maximum)
    result = df.loc[mask]
    if copy:
        result = result.copy()
    return _finish("filter_by_value_range", df.shape, result)
