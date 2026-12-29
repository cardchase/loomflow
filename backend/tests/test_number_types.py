"""The answer must not depend on how a file or database happens to store its numbers."""
import re

import polars as pl
import pytest

VALUES = [120, 3, 127, 90, 127, 14, 55, 126, 101, 2, 77, 127] * 4
BASE = pl.DataFrame({
    "g": ["a", "b", "c"] * 16, "h": ["x", "y"] * 24, "v": VALUES, "w": [1, 2, 3, 100, 5, 6] * 8,
    "d": pl.date_range(pl.date(2020, 1, 1), pl.date(2023, 12, 1), "1mo", eager=True)})
TYPES = [pl.Int8, pl.UInt8, pl.Int16, pl.Int32, pl.UInt32, pl.UInt64, pl.Decimal(20, 2)]
FORMULAS = ["[v] + [w]", "[v] * [w] * 1000", "[w] - [v]", "-[v]", "[v] / [w]", "1 / [v]", "100 * [w] / ([v] + 1)", "[v] % 7", "Abs([w] - [v])", "Pow([v], 3)", "Round([v] / 7, 2)", "Average([v], [w])",
            "Max([v], [w])", "Coalesce([v], 0) + 1", "IF [v] > 100 THEN [v] ELSE 0 ENDIF", "Sqrt([v])", "Mod([v], [w])", "[v] - 1 - [w] * 2", "Floor([v])", "Sign([w] - [v])", "ToNumber([v]) * 2"]
CASES = {
    "summarize": [{"actions": [{"column": "g", "action": "group_by"}, *[{"column": "v", "action": a, "output": a} for a in ("sum", "count", "mean", "median", "min", "max", "std", "var", "mode", "first", "last", "count_unique")]]},
                  {"actions": [{"column": "v", "action": "sum"}]}],
    "pivot": [{"index": ["g"], "columns": "h", "values": "v", "aggregate_function": f} for f in ("sum", "mean", "median", "max", "count")],
    "running_total": [{"columns": ["v"], "method": m, "group_by": g} for m in ("sum", "average", "percent", "change", "percent_change") for g in ([], ["g"])],
    "weighted_average": [{"value": "v", "weight": "w"}, {"value": "v", "weight": "w", "group_by": ["g"]}],
    "formula": [{"formulas": [{"output_column": "out", "expression": f, "data_type": "Auto"}]} for f in FORMULAS],
    "multi_row_formula": [{"output_column": "out", "expression": "[v] - [Row-1:v]"}],
    "multi_field_formula": [{"columns": ["v", "w"], "expression": "[_CurrentField_] * 3 - 200"}],
    "filter": [{"filterType": "basic", "conditions": [{"column": "v", "operator": o, "value": "101"}]} for o in ("==", ">", "<=", "in")],
    "rank": [{"column": "v"}], "outliers": [{"columns": ["v", "w"], "method": m} for m in ("iqr", "zscore", "mad")],
    "imputation": [{"columns": ["v"], "method": m} for m in ("mean", "median", "interpolate")],
    "binning": [{"column": "v"}], "clustering": [{"columns": ["v", "w"], "clusters": 3}], "correlation": [{"columns": ["v", "w"]}],
    "forecast": [{"date": "d", "value": "v", "periods": 3}], "data_profiler": [{}], "predict": [{"target": "v", "features": ["w", "g"], "model": "tree", "task": "regression"}],
    "mask_data": [{"columns": ["v"], "method": "generalise"}], "sort": [{"rules": [{"column": "v", "order": "asc"}]}], "unpivot": [{"id_vars": ["g", "h", "d"], "value_vars": ["v", "w"]}],
    "validate_data": [{"rules": [{"column": "v", "check": "at_most", "value": "100"}]}],
    "visualization": [{"chartType": k, "xAxis": "g", "yAxis": "v", "aggregation": "sum"} for k in ("bar", "pie", "treemap", "line")],
}


def plain(result):
    """Every cell as a rounded number or as text, so only real differences show."""
    frames = result if isinstance(result, dict) else {"output": result}
    out = {}
    for port, df in frames.items():
        rows = []
        for row in df.iter_rows():
            cells = []
            for v in row:
                if isinstance(v, str) and v.startswith("<style>"):
                    v = re.sub(r"(\d)\.0\b", r"\1", re.sub(r"[0-9a-f]{8}-[0-9a-f-]{27}", "", v))
                try:
                    cells.append(round(float(v), 6))
                except (TypeError, ValueError):
                    cells.append(re.sub(r"U?Int\d+|Float\d+|Decimal\(.*?\)", "number", str(v)))
            rows.append(cells)
        out[port] = (df.columns, rows)
    return out


@pytest.mark.parametrize("dtype", TYPES, ids=str)
@pytest.mark.parametrize("tool", CASES)
def test_same_answer_for_every_number_type(run, tool, dtype):
    for params in CASES[tool]:
        usual = plain(run(tool, params, input=BASE))
        other = plain(run(tool, params, input=BASE.with_columns(pl.col("v", "w").cast(dtype))))
        assert other == usual, params


def test_totals_go_past_two_billion(run):
    df = pl.DataFrame({"n": pl.Series([2_000_000_000, 2_000_000_000], dtype=pl.Int32)})
    assert run("summarize", {"actions": [{"column": "n", "action": "sum", "output": "t"}]}, input=df).item() == 4_000_000_000
    assert run("formula", {"formulas": [{"output_column": "t", "expression": "[n] * 2"}]}, input=df)["t"].to_list() == [4_000_000_000] * 2


def test_a_total_that_does_not_fit_is_an_error():
    from app.engine import execute_pipeline
    huge = "n" + "\n900000000000000000" * 11
    reply = execute_pipeline({"session_id": "overflow", "nodes": [
        {"id": "1", "type": "textInput", "parameters": {"textContent": huge}},
        {"id": "2", "type": "summarize", "parameters": {"actions": [{"column": "n", "action": "sum"}]}}], "edges": [{"source": "1", "target": "2"}]})
    assert reply["failed_nodes"] == ["2"] and "too big for a whole number" in reply["results"]["2"]["error"]


def test_long_ids_are_compared_digit_by_digit(run):
    ids = [9007199254740992, 9007199254740993]
    for df in (pl.DataFrame({"id": ids}), pl.DataFrame({"id": [str(i) for i in ids]})):
        out = run("filter", {"filterType": "custom", "customExpression": "[id] = 9007199254740993"}, input=df)
        assert out["true"].height == 1
        out = run("filter", {"filterType": "basic", "conditions": [{"column": "id", "operator": "==", "value": "9007199254740993"}]}, input=df)
        assert out["true"].height == 1


def test_decimal_columns_are_not_rounded(run):
    df = pl.DataFrame({"price": pl.Series(["0.01", "7.00"]).cast(pl.Decimal(20, 2)), "rate": pl.Series(["0.05", "0.30"]).cast(pl.Decimal(20, 2)), "n": [3, 3]})
    ask = lambda e: run("formula", {"formulas": [{"output_column": "x", "expression": e}]}, input=df)["x"].to_list()
    assert ask("[price] * [rate]") == pytest.approx([0.0005, 2.1])
    assert ask("[price] / [n]") == pytest.approx([0.01 / 3, 7 / 3])
    assert ask("[n] / [price]") == pytest.approx([300, 3 / 7])
    assert [str(v) for v in ask("[price] + [rate]")] == ["0.06", "7.30"]
