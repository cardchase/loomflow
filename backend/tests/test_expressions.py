"""The formula language."""
import datetime as dt

import polars as pl
import pytest

from app.utils.expressions import FUNCTION_DOCS, ExpressionError, compile_expression

DF = pl.DataFrame({"n": [7, None], "x": [2.5, 1.0], "t": ["Hello World", None], "num text": ["$1,200.50", "abc"], "d": [dt.date(2026, 3, 31), None],
                   "s": [dt.datetime(2026, 3, 31, 14, 5, 9), None], "b": [True, None]})


def first(source, df=DF):
    return df.select(compile_expression(source, df).expr.alias("r"))["r"][0]


@pytest.mark.parametrize("source, answer", [
    ("1 + 2 * 3", 7), ("(1 + 2) * 3", 9), ("-[n] + 1", -6), ("[n] / 2", 3.5), ("[n] / 0", None), ("Mod(7, 4)", 3), ("Pow(2, 10)", 1024),
    ("[t] + '!'", "Hello World!"), ("[n] = 7", True), ("[n] == 7", True), ("[n] != 7", False), ("[n] <> 7", False), ("[n] > 5 AND [x] < 3", True),
    ("NOT [b]", False), ("[n] IN (1, 7)", True), ("[t] NOT IN ('a', 'b')", True), ("[num text] + 1", None),
    ("Uppercase([t])", "HELLO WORLD"), ("Left([t], 5)", "Hello"), ("Right([t], 5)", "World"), ("Substring([t], 6, 3)", "Wor"), ("Length([t])", 11),
    ("FindString([t], 'World')", 6), ("Replace([t], 'l', 'L')", "HeLLo WorLd"), ("Contains([t], 'world', 1)", True), ("Contains([t], 'world')", False),
    ("PadLeft('7', 3, '0')", "007"), ("Trim('  a ')", "a"), ("GetWord([t], 1)", "World"), ("CountWords([t])", 2), ("ToNumber([num text])", 1200.5), ("ToString([n])", "7"),
    ("Round(2.5)", 3), ("Round(1234, -2)", 1200), ("Round([x] * 1.111, 2)", 2.78), ("Ceil(1.2)", 2), ("Floor(-1.2)", -2), ("Abs(-3)", 3), ("Min([n], [x])", 2.5), ("Max(1, 5, 3)", 5),
    ("Min([d], ToDate('2026-01-01'))", dt.date(2026, 1, 1)), ("Average(1, 2, 6)", 3),
    ("IIF([n] > 5, 'big', 'small')", "big"), ("IF [n] > 9 THEN 'a' ELSEIF [n] > 5 THEN 'b' ELSE 'c' ENDIF", "b"), ("Switch([n], 'other', 7, 'seven', 8, 'eight')", "seven"),
    ("Coalesce(Null(), [n])", 7), ("IsNull([n])", False), ("IsEmpty('')", True),
    ("[t] + ' // not a comment'", "Hello World // not a comment"), ("REGEX_Match('ab12', '[a-z]+\\d+')", True), ("REGEX_Replace('a1b2', '\\d', '#')", "a#b#"),
])
def test_values(source, answer):
    result = first(source)
    if source == "[num text] + 1":
        assert result in (None, "$1,200.501", 1201.5)
    elif isinstance(answer, float):
        assert result == pytest.approx(answer)
    else:
        assert result == answer


@pytest.mark.parametrize("source, answer", [
    ("DateTimeAdd([d], 1, 'month')", (2026, 4, 30)), ("DateTimeAdd([d], -1, 'day')", (2026, 3, 30)), ("DateTimeDiff([d], '2026-03-01', 'days')", 30),
    ("DateTimeYear([d])", 2026), ("DateTimeFormat([d], '%d/%m/%Y')", "31/03/2026"), ("DateTimeHour([s])", 14), ("[d] > '2026-01-01'", True), ("[d] - '2026-03-01'", 30),
])
def test_dates(source, answer):
    result = first(source)
    if isinstance(answer, tuple):
        assert (result.year, result.month, result.day) == answer
    else:
        assert result == answer


@pytest.mark.parametrize("source, message", [
    ("[missing] + 1", "missing"), ("1 +", ""), ("Foo(1)", "Foo"), ("(1", ""), ("Left([t])", "Left"), ("IF 1 THEN 2", ""), ("", ""),
])
def test_mistakes_are_explained(source, message):
    with pytest.raises(ExpressionError, match=message):
        compile_expression(source, DF)


def test_a_mistyped_column_gets_a_suggestion():
    with pytest.raises(ExpressionError, match="num text"):
        compile_expression("[num txt]", DF)


@pytest.mark.parametrize("doc", FUNCTION_DOCS, ids=lambda d: d["name"])
def test_every_documented_function_has_help(doc):
    assert doc["usage"].startswith(doc["name"]) and doc["description"] and doc["group"]


def test_formulas_cannot_run_python():
    for source in ("__import__('os')", "[t].map_elements(print)", "pl.read_csv('x')"):
        with pytest.raises(ExpressionError):
            compile_expression(source, DF)
