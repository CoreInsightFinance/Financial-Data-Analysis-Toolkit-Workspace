import pandas as pd
import pytest

import fda_toolkit as fda
from fda_toolkit import core


def test_column_structure_cleaners() -> None:
    df = pd.DataFrame(
        {
            "old": [1, 2],
            "empty": [None, " "],
            "constant": ["x", "x"],
            "sparse": [None, 1],
            "keep": [3, 4],
        }
    )

    result = fda.rename_columns(df, {"old": "identifier"})
    result = fda.drop_empty_columns(result)
    result = fda.drop_constant_columns(result)
    result = fda.drop_sparse_columns(result, threshold=0.5)

    assert result.columns.tolist() == ["identifier", "keep"]


def test_select_reorder_combine_and_split_columns() -> None:
    df = pd.DataFrame({"first": ["Ada"], "last": ["Lovelace"], "id": [1]})

    combined = fda.combine_columns(df, ["first", "last"], "name")
    split = fda.split_column(combined, "name", " ", ["given_name", "family_name"])
    reordered = fda.reorder_columns(split, ["id", "given_name", "family_name"])
    selected = fda.select_columns(reordered, ["id", "name"])

    assert combined.loc[0, "name"] == "Ada Lovelace"
    assert split.loc[0, "family_name"] == "Lovelace"
    assert reordered.columns[:3].tolist() == ["id", "given_name", "family_name"]
    assert selected.columns.tolist() == ["id", "name"]


def test_classify_and_select_columns_by_type() -> None:
    df = pd.DataFrame(
        {
            "amount": [1.5],
            "label": pd.Series(["sale"], dtype="string"),
            "date": pd.to_datetime(["2026-01-01"]),
            "approved": [True],
        }
    )

    groups = fda.classify_columns(df)

    assert groups == {
        "numerical": ["amount"],
        "categorical": ["label"],
        "datetime": ["date"],
        "boolean": ["approved"],
    }
    assert fda.select_columns_by_type(df, "numerical") == ["amount"]
    assert fda.select_columns_by_type(df, "categorical", "dataframe").columns.tolist() == ["label"]


def test_missing_and_structural_row_cleaners() -> None:
    df = pd.DataFrame(
        {
            "id": [None, "id", 1, 2, None, "Total", None],
            "amount": [None, "amount", 10, None, None, 10, None],
            "note": [None, "note", "ok", None, "present", None, None],
        }
    )

    result = fda.trim_leading_trailing_rows(df)
    result = fda.remove_repeated_headers(result)
    result = fda.remove_summary_rows(result, columns=["id"])
    result = fda.drop_empty_rows(result)
    result = fda.drop_sparse_rows(result, threshold=2 / 3)
    result = fda.drop_missing_required(result, ["id"])

    assert result["id"].tolist() == [1]


def test_explicit_and_range_row_filters() -> None:
    df = pd.DataFrame(
        {
            "date": ["2026-01-01", "2026-02-01", "invalid"],
            "amount": [10, 20, 30],
        }
    )

    explicit = fda.filter_rows(df, lambda frame: frame["amount"] >= 20)
    dated = fda.filter_by_date_range(df, "date", start="2026-01-15", end="2026-12-31")
    valued = fda.filter_by_value_range(df, "amount", minimum=15, maximum=25)

    assert explicit["amount"].tolist() == [20, 30]
    assert dated["amount"].tolist() == [20]
    assert valued["amount"].tolist() == [20]


def test_convert_multiple_date_columns() -> None:
    df = pd.DataFrame(
        {
            "invoice_date": ["01/02/2026", "invalid"],
            "payment_date": ["2026-02-10", "2026-02-11"],
        }
    )

    result = fda.convert_date_columns(
        df,
        ["invoice_date", "payment_date"],
        formats={"invoice_date": "%d/%m/%Y", "payment_date": "%Y-%m-%d"},
    )

    assert result.loc[0, "invoice_date"] == pd.Timestamp("2026-02-01")
    assert pd.isna(result.loc[1, "invoice_date"])
    assert pd.api.types.is_datetime64_any_dtype(result["payment_date"])


def test_new_functions_appear_in_core_info() -> None:
    functions = set(fda.info("core").data["function"])

    assert "classify_columns()" in functions
    assert "drop_empty_rows()" in functions
    assert "convert_date_columns()" in functions


def test_functions_can_be_imported_by_core_level() -> None:
    df = pd.DataFrame({"empty": [None], "amount": [1]})

    assert core.drop_empty_columns(df).columns.tolist() == ["amount"]
    assert core.classify_columns(df)["numerical"] == ["amount"]


def _raw_report() -> pd.DataFrame:
    # Mimics an Excel report loaded with header=None: title, note, headers, data
    return pd.DataFrame(
        [
            ["Month end report", None, None],
            ["[Note 1]", " ", None],
            [" Cost centre ", "Budget", "Actual"],
            ["Finance", 100, 90.5],
            ["Operations", 200, 210.0],
        ]
    )


def test_promote_header_row_finds_header_and_restores_types() -> None:
    raw = _raw_report()
    original = raw.copy()

    result = fda.promote_header_row(raw)

    assert result.columns.tolist() == ["Cost centre", "Budget", "Actual"]
    assert result.index.tolist() == [0, 1]
    assert result["Budget"].sum() == 300
    assert pd.api.types.is_integer_dtype(result["Budget"])
    assert pd.api.types.is_float_dtype(result["Actual"])
    pd.testing.assert_frame_equal(raw, original)


def test_promote_header_row_accepts_explicit_row_and_names_blank_headers() -> None:
    raw = _raw_report()
    raw.iloc[2, 1] = " "

    # A blank header makes a data row fuller, so the position is given by hand
    result = core.promote_header_row(raw, row=2)

    assert result.columns.tolist() == ["Cost centre", "unnamed_1", "Actual"]
    assert len(result) == 2


def test_promote_header_row_rejects_invalid_input() -> None:
    with pytest.raises(ValueError, match="row must be between"):
        fda.promote_header_row(_raw_report(), row=5)
    with pytest.raises(ValueError, match="row must be between"):
        fda.promote_header_row(_raw_report(), row=-1)
    with pytest.raises(ValueError, match="search_rows"):
        fda.promote_header_row(_raw_report(), search_rows=0)
    with pytest.raises(ValueError, match="empty"):
        fda.promote_header_row(pd.DataFrame())


def test_fill_missing_forward_and_backward() -> None:
    df = pd.DataFrame({"balance": [1.0, None, 3.0]})

    assert fda.fill_missing(df, strategy="ffill")["balance"].tolist() == [1.0, 1.0, 3.0]
    assert fda.fill_missing(df, strategy="bfill")["balance"].tolist() == [1.0, 3.0, 3.0]


def test_clean_column_headers_can_keep_capitals() -> None:
    df = pd.DataFrame({"Budget (GBP)": [1]})

    assert fda.clean_column_headers(df, lowercase=False).columns.tolist() == ["Budget_GBP"]
    assert fda.clean_column_headers(df).columns.tolist() == ["budget_gbp"]


def test_combine_header_rows_joins_merged_groups() -> None:
    raw = pd.DataFrame(
        [
            ["Budget report", None, None, None, None, None],
            ["Cost centre", None, "January", None, "February", None],
            [None, "Code", "Budget", "Actual", "Budget", "Actual"],
            ["Finance", "F1", 100, 90, 110, 120],
        ]
    )

    result = fda.combine_header_rows(raw, first_row=1)

    # "Cost centre" is merged downwards, so it must not spread onto "Code"
    assert result.columns.tolist() == [
        "Cost centre",
        "Code",
        "January_Budget",
        "January_Actual",
        "February_Budget",
        "February_Actual",
    ]
    assert len(result) == 1
    assert pd.api.types.is_integer_dtype(result["January_Budget"])


def test_combine_header_rows_handles_three_levels_and_no_fill() -> None:
    raw = pd.DataFrame(
        [
            ["2025", None, "2026", None],
            ["Q1", None, None, "Q2"],
            ["Budget", "Actual", "Budget", "Budget"],
            [1, 2, 3, 4],
        ]
    )

    filled = fda.combine_header_rows(raw, n_rows=3)
    unfilled = fda.combine_header_rows(raw, n_rows=3, fill_groups=False)

    # "Q1" belongs to 2025 and must not carry into 2026
    assert filled.columns.tolist() == [
        "2025_Q1_Budget",
        "2025_Q1_Actual",
        "2026_Budget",
        "2026_Q2_Budget",
    ]
    assert unfilled.columns[1] == "Actual"
    with pytest.raises(ValueError, match="inside the DataFrame"):
        fda.combine_header_rows(raw, first_row=3)
    with pytest.raises(ValueError, match="at least 2"):
        fda.combine_header_rows(raw, n_rows=1)


def test_fill_down_labels_respects_outer_groups() -> None:
    df = pd.DataFrame(
        {
            "region": ["North", None, " ", "South", None],
            "department": ["Finance", None, "Sales", None, "Legal"],
            "amount": [1.0, None, 3.0, 4.0, 5.0],
        },
        index=[7, 7, 8, 9, 9],
    )
    original = df.copy()

    result = fda.fill_down_labels(df, ["region", "department"])

    assert result["region"].tolist() == ["North", "North", "North", "South", "South"]
    assert result["department"].iloc[:3].tolist() == ["Finance", "Finance", "Sales"]
    # The first South row has no department, and "Sales" belongs to North
    assert pd.isna(result["department"].iloc[3])
    assert pd.isna(result["amount"].iloc[1])
    pd.testing.assert_frame_equal(df, original)
    with pytest.raises(ValueError, match="Columns not found"):
        fda.fill_down_labels(df, "missing")


def test_cut_rows_after_drops_footnotes_only() -> None:
    df = pd.DataFrame(
        {
            "account": ["Cash", "Notes receivable", None, "Source: ledger", "Sales"],
            "comment": ["ok", "STOP", "ok", None, None],
        }
    )

    assert fda.cut_rows_after(df)["account"].iloc[:2].tolist() == ["Cash", "Notes receivable"]
    assert len(fda.cut_rows_after(df)) == 3
    assert len(fda.cut_rows_after(df, "stop", columns="comment")) == 1
    assert len(fda.cut_rows_after(df, "appendix")) == 5
    with pytest.raises(ValueError, match="markers"):
        fda.cut_rows_after(df, [])


@pytest.mark.parametrize("dtype", [None, "object", "string"])
def test_coerce_empty_to_nan_handles_every_text_type(dtype: str | None) -> None:
    df = pd.DataFrame(
        {"supplier": pd.Series(["Acme", "N/A", " ", ""], dtype=dtype), "amount": [1, 2, 3, 4]}
    )

    result = fda.coerce_empty_to_nan(df)

    assert result["supplier"].isna().tolist() == [False, True, True, True]
    assert result["amount"].tolist() == [1, 2, 3, 4]
    assert df["supplier"].isna().sum() == 0
