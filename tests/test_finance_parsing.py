import pandas as pd
import pytest

import fda_toolkit as fda

AMOUNTS = {
    "£1,000": 1000.0,
    "(1,250.50)": -1250.5,
    "(£200)": -200.0,
    "£(200)": -200.0,
    "-£ 75.25": -75.25,
    " ( 10 ) ": -10.0,
    "0": 0.0,
}


@pytest.mark.parametrize("dtype", [None, "object", "string"])
@pytest.mark.parametrize("parser", [fda.parse_currency, fda.clean_accounting_negative])
def test_amount_parsers_read_every_common_layout(parser, dtype) -> None:
    amounts = pd.Series([*AMOUNTS, "n/a", None], dtype=dtype, index=range(5, 14))

    result = parser(amounts)

    assert result.iloc[:-2].tolist() == list(AMOUNTS.values())
    assert result.iloc[-2:].isna().all()
    assert result.index.equals(amounts.index)
    assert result.dtype == "float64"


@pytest.mark.parametrize("parser", [fda.parse_currency, fda.clean_accounting_negative])
def test_amount_parsers_accept_continental_separators(parser) -> None:
    amounts = pd.Series(["(€1.250,50)", "3,5"])

    assert parser(amounts, thousands=".", decimal=",").tolist() == [-1250.5, 3.5]


def test_numeric_input_rules() -> None:
    amounts = pd.Series([1.5, -2.0])

    assert fda.clean_accounting_negative(amounts, thousands=".").tolist() == [1.5, -2.0]
    with pytest.raises(TypeError, match="object/string"):
        fda.parse_currency(amounts)


def test_quick_clean_finance_keeps_credits_in_the_total() -> None:
    df = pd.DataFrame(
        {
            "Invoice ID": ["A1", "A2", "A3"],
            "Date": ["01/02/2026", "02/02/2026", ""],
            "Amount": ["£1,000", "(£250.50)", "n/a"],
        }
    )

    result = fda.quick_clean_finance(
        df, primary_key="invoice_id", date_cols=["date"], currency_cols=["amount"]
    )

    assert result["amount"].sum() == 749.5
    assert result["amount"].isna().sum() == 1
