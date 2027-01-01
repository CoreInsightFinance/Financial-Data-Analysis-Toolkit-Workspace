# FDA Toolkit function reference

FDA Toolkit 0.5.0 provides 91 registered functions across eight levels. Import
the package as `fda` for top-level access, or import `core` to group cleaning
operations together.

```python
import fda_toolkit as fda
from fda_toolkit import core
```

## Discover functions

`info()` displays `level`, `module`, `function`, and `detail`. Its headers and
values are left-aligned for readable notebook output.

```python
fda.info()                         # All functions, grouped by level
fda.info("level")                  # Same output as fda.info()
fda.info("core")                   # Only core functions
fda.info("finance")                # Only finance functions
fda.info("function")               # Sort all functions by name
fda.info(module="core.rows")       # Filter to a module
fda.info(level="core")             # Explicit level filter
```

The level order is `core`, `features`, `finance`, `validation`, `reporting`,
`input_output`, `pipelines`, and `utils`.

## Core column management

All DataFrame-changing functions use `copy=True` by default, leaving the input
unchanged.

| Function | Main parameters | Purpose |
|---|---|---|
| `clean_column_headers()` | `lowercase`, `replace_spaces_with`, `remove_non_alnum` | Standardize column names. |
| `make_unique_columns()` | `copy` | Add suffixes to duplicate names. |
| `rename_columns()` | `mapping` | Rename columns with collision validation. |
| `drop_empty_columns()` | `copy` | Remove entirely missing or blank columns. |
| `drop_constant_columns()` | `include_missing` | Remove columns with no more than one distinct value. |
| `drop_sparse_columns()` | `threshold` | Remove columns at or above a missing-value proportion. |
| `select_columns()` | `columns` | Keep selected columns in the requested order. |
| `reorder_columns()` | `columns`, `append_remaining` | Move selected columns to the front. |
| `combine_columns()` | `columns`, `output_column`, `separator` | Join columns into one text value. |
| `split_column()` | `column`, `separator`, `output_columns` | Split one column into named columns. |
| `classify_columns()` | `df` | Group names by numerical, categorical, datetime, and boolean type. |
| `select_columns_by_type()` | `column_type`, `return_type` | Return typed column names or a typed DataFrame. |

```python
df = core.rename_columns(df, {"txn_dt": "transaction_date"})
df = core.drop_empty_columns(df)
df = core.drop_sparse_columns(df, threshold=0.90)

groups = core.classify_columns(df)
numerical_columns = groups["numerical"]
categorical_df = core.select_columns_by_type(
    df,
    "categorical",
    return_type="dataframe",
)
```

Thresholds are proportions from `0` to `1`. For example, `0.90` means 90%.

## Core row cleaning

| Function | Main parameters | Purpose |
|---|---|---|
| `drop_empty_rows()` | `copy` | Remove rows containing no meaningful values. |
| `drop_sparse_rows()` | `threshold` | Remove rows at or above a missing-value proportion. |
| `drop_missing_required()` | `columns`, `how` | Remove rows missing required fields. |
| `filter_rows()` | `condition`, `keep` | Filter using a Boolean Series or callable. |
| `promote_header_row()` | `row`, `search_rows` | Turn a row inside the data into the column headers. |
| `combine_header_rows()` | `first_row`, `n_rows`, `separator`, `fill_groups` | Join stacked header rows into one header. |
| `fill_down_labels()` | `columns` | Repeat labels down merged or grouped rows. |
| `cut_rows_after()` | `markers`, `columns` | Drop a marker row such as Notes and everything below it. |
| `remove_repeated_headers()` | `copy` | Remove headers repeated inside imported data. |
| `remove_summary_rows()` | `labels`, `columns` | Remove Total, Subtotal, and similar spreadsheet rows. |
| `trim_leading_trailing_rows()` | `copy` | Remove blank rows surrounding the dataset. |
| `filter_by_date_range()` | `column`, `start`, `end`, `inclusive` | Keep rows inside a date range. |
| `filter_by_value_range()` | `column`, `minimum`, `maximum`, `inclusive` | Keep rows inside a numeric range. |

```python
df = core.trim_leading_trailing_rows(df)
df = core.remove_repeated_headers(df)
df = core.remove_summary_rows(df, columns=["description"])
df = core.drop_empty_rows(df)
df = core.drop_missing_required(df, ["transaction_id", "amount"])
df = core.filter_rows(df, lambda data: data["status"].eq("posted"))
```

Range filters discard missing or unparseable values in the selected column.
Provide at least one boundary. Valid `inclusive` values are `"both"`, `"left"`,
`"right"`, and `"neither"`.

## Core type conversion

| Function | Purpose |
|---|---|
| `convert_data_types()` | Convert columns using a dtype mapping. |
| `clean_numeric_column()` | Parse formatted numeric strings. |
| `clean_boolean_column()` | Normalize Boolean-like values. |
| `clean_date_column()` | Convert one Series to datetime. |
| `convert_date_columns()` | Convert several DataFrame columns to datetime. |

```python
df = core.convert_date_columns(
    df,
    ["invoice_date", "payment_date"],
    formats={
        "invoice_date": "%d/%m/%Y",
        "payment_date": "%Y-%m-%d",
    },
    errors="coerce",
    utc=False,
    normalize=False,
)
```

With `errors="coerce"`, invalid dates become `NaT`. With `errors="raise"`, the
conversion stops at the first invalid value.

## Complete cleaning workflow

```python
import fda_toolkit as fda
from fda_toolkit import core

df = fda.read_csv_safely("transactions.csv")

df = core.clean_column_headers(df)
df = core.trim_leading_trailing_rows(df)
df = core.remove_repeated_headers(df)
df = core.remove_summary_rows(df)
df = core.drop_empty_columns(df)
df = core.drop_empty_rows(df)
df = core.drop_missing_required(df, ["transaction_id", "date", "amount"])
df = core.convert_date_columns(df, ["date"], errors="coerce")
df["amount"] = core.clean_numeric_column(df["amount"])
df = core.filter_by_date_range(df, "date", start="2026-01-01")

column_groups = core.classify_columns(df)
fda.quick_check(df)
```

## Further help

Use Python help for complete parameter and return-value documentation:

```python
help(core.drop_sparse_rows)
help(core.convert_date_columns)
```

See the [quick reference](../QUICK_REFERENCE.md) for compact recipes and the
[README](../README.md) for installation, package levels, and broader examples.
