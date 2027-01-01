import pandas as pd
import pytest

import fda_toolkit as fda

DTYPES = [None, "object", "string"]

# Each case: function, input values, expected output. None marks a missing value.
CASES = {
    "parse_percentage": (fda.parse_percentage, ["25%", "-5%", "0.1", None], [0.25, -0.05, 0.1]),
    "clean_text_column": (
        fda.clean_text_column,
        ["  Month   end ", "Accrual", None],
        ["Month end", "Accrual"],
    ),
    "standardize_text_values": (
        lambda s: fda.standardize_text_values(s, {"yes": "Y", "no": "N"}),
        ["Yes", "NO", None],
        ["Y", "N"],
    ),
    "clean_categorical_column": (
        fda.clean_categorical_column,
        [" Opex ", "CAPEX", None],
        ["opex", "capex"],
    ),
    "standardize_entity_names": (
        lambda s: fda.standardize_entity_names(s, {"acme ltd": "Acme", "beta": "Beta"}),
        [" ACME Ltd", "beta", None],
        ["Acme", "Beta"],
    ),
    "strip_legal_suffixes": (
        fda.strip_legal_suffixes,
        ["Acme LIMITED", "Beta plc", None],
        ["Acme", "Beta"],
    ),
    "normalize_reference_codes": (
        fda.normalize_reference_codes,
        ["inv-2026/001", "PO 77", None],
        ["INV2026001", "PO77"],
    ),
    "rare_category_handler": (
        lambda s: fda.rare_category_handler(s, min_count=2),
        ["Rent", "Rent", "Travel", None],
        ["Rent", "Rent", "Other"],
    ),
}


@pytest.mark.parametrize("dtype", DTYPES)
@pytest.mark.parametrize("name", CASES)
def test_text_functions_accept_every_text_type_and_keep_missing(
    name: str, dtype: str | None
) -> None:
    function, values, expected = CASES[name]
    series = pd.Series(values, dtype=dtype, index=range(3, 3 + len(values)))
    original = series.copy()

    result = function(series)

    assert result.iloc[:-1].tolist() == pytest.approx(expected)
    assert pd.isna(result.iloc[-1])
    assert result.index.equals(series.index)
    pd.testing.assert_series_equal(series, original)


@pytest.mark.parametrize("dtype", DTYPES)
def test_limit_cardinality_groups_everything_outside_the_top(dtype: str | None) -> None:
    series = pd.Series(["Rent", "Rent", "Travel", None], dtype=dtype)

    # Missing values are not a top category, so they are grouped as well
    assert fda.limit_cardinality(series, top_n=1).tolist() == ["Rent", "Rent", "Other", "Other"]


@pytest.mark.parametrize("dtype", DTYPES)
def test_validate_category_set_flags_unknown_and_missing(dtype: str | None) -> None:
    series = pd.Series(["Opex", "CAPEX", "Other", None], dtype=dtype)

    result = fda.validate_category_set(series, ["opex", "capex"])

    assert result.tolist() == [False, False, True, True]


@pytest.mark.parametrize(
    "function",
    [
        fda.parse_percentage,
        fda.clean_text_column,
        lambda s: fda.standardize_text_values(s, {}),
        fda.clean_categorical_column,
        lambda s: fda.standardize_entity_names(s, {}),
        fda.strip_legal_suffixes,
        fda.normalize_reference_codes,
        fda.limit_cardinality,
        fda.rare_category_handler,
        lambda s: fda.validate_category_set(s, []),
    ],
)
def test_text_functions_still_reject_numbers(function) -> None:
    with pytest.raises(TypeError, match="object/string"):
        function(pd.Series([1, 2]))


@pytest.mark.parametrize("dtype", DTYPES)
@pytest.mark.parametrize("function", [fda.standardize_entity_names, fda.standardize_text_values])
def test_mapping_functions_keep_the_case_of_unmapped_values(function, dtype: str | None) -> None:
    series = pd.Series(["ACME Inc", "acme inc", "Smith Ltd", None], dtype=dtype)

    result = function(series, {"Acme Inc": "Acme"})
    exact = function(series, {"ACME Inc": "Acme"}, case_insensitive=False)

    assert result.iloc[:3].tolist() == ["Acme", "Acme", "Smith Ltd"]
    assert exact.iloc[:3].tolist() == ["Acme", "acme inc", "Smith Ltd"]
    assert pd.isna(result.iloc[3]) and pd.isna(exact.iloc[3])
