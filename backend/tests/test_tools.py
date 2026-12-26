"""Every tool that works on tables, checked against answers worked out by hand."""
import datetime as dt

import polars as pl
import pytest
from polars.testing import assert_frame_equal

SALES = pl.DataFrame({
    "Region": ["North", "South", "North", "East", "South", None],
    "Rep": ["Ann", "Bob", "Cid", "Dee", "Bob", "Eve"],
    "Units": [10, 20, 30, None, 50, 5],
    "Price": [1.5, 2.0, 2.5, 4.0, 1.0, 3.0],
    "Day": [dt.date(2026, 1, d) for d in (1, 2, 3, 4, 5, 6)],
})


def cond(column, operator, value="", logic="AND"):
    return {"column": column, "operator": operator, "value": value, "logic": logic}


# -- prep

@pytest.mark.parametrize("conditions, reps", [
    ([cond("Units", ">", "15")], ["Bob", "Cid", "Bob"]),
    ([cond("Units", "<=", "10")], ["Ann", "Eve"]),
    ([cond("Region", "==", "North")], ["Ann", "Cid"]),
    ([cond("Region", "!=", "North")], ["Bob", "Dee", "Bob"]),
    ([cond("Region", "is_null")], ["Eve"]),
    ([cond("Region", "in", "North, East")], ["Ann", "Cid", "Dee"]),
    ([cond("Rep", "contains", "e")], ["Dee", "Eve"]),
    ([cond("Day", ">=", "2026-01-05")], ["Bob", "Eve"]),
    ([cond("Region", "==", "North"), cond("Units", ">", "15")], ["Cid"]),
    ([cond("Region", "==", "North"), cond("Region", "==", "East", "OR")], ["Ann", "Cid", "Dee"]),
])
def test_filter_conditions(run, conditions, reps):
    out = run("filter", {"conditions": conditions}, input=SALES)
    assert out["true"]["Rep"].to_list() == reps
    assert out["true"].height + out["false"].height == SALES.height


def test_filter_custom_expression_and_old_sql(run):
    assert run("filter", {"filterType": "custom", "customExpression": "[Units] * [Price] > 40 AND [Region] = 'South'"}, input=SALES)["true"].height == 1 + 0 * 1 + 0
    assert run("filter", {"filterType": "custom", "customExpression": "Units BETWEEN 10 AND 20"}, input=SALES)["true"].height == 2


def test_filter_reports_a_bad_expression(run):
    with pytest.raises(ValueError, match="Unitz"):
        run("filter", {"filterType": "custom", "customExpression": "[Unitz] > 1"}, input=SALES)


def test_select(run):
    config = [{"name": "Price", "rename": "Cost", "type": "String", "order_index": 0}, {"name": "Rep", "order_index": 1}, {"name": "Day", "keep": False}]
    out = run("select", {"columns": config, "keepUnknown": False}, input=SALES)
    assert out.columns == ["Cost", "Rep"] and out["Cost"][0] == "1.5"
    assert run("select", {"columns": config, "keepUnknown": True}, input=SALES).columns == ["Cost", "Rep", "Region", "Units"]
    with pytest.raises(ValueError, match="Two columns"):
        run("select", {"columns": [{"name": "Rep", "rename": "X"}, {"name": "Day", "rename": "X"}]}, input=SALES)


def test_formula_steps_can_use_earlier_ones(run):
    out = run("formula", {"formulas": [{"output_column": "Total", "expression": "[Units] * [Price]"}, {"output_column": "Big", "expression": "IF [Total] >= 40 THEN 'yes' ELSE 'no' ENDIF"}]}, input=SALES)
    assert out["Total"].to_list() == [15, 40, 75, None, 50, 15]
    assert out["Big"].to_list() == ["no", "yes", "yes", "no", "yes", "no"]


def test_sort_puts_nulls_last_and_is_stable(run):
    out = run("sort", {"rules": [{"column": "Region", "order": "desc"}, {"column": "Units", "order": "desc"}]}, input=SALES)
    assert out["Rep"].to_list() == ["Bob", "Bob", "Cid", "Ann", "Dee", "Eve"] and out["Units"].to_list()[:2] == [50, 20]


def test_unique(run):
    out = run("unique", {"columns": ["Rep"]}, input=SALES)
    assert out["unique"].height == 5 and out["duplicate"]["Units"].to_list() == [50]
    assert run("unique", {"columns": ["Rep"], "keep": "last"}, input=SALES)["duplicate"]["Units"].to_list() == [20]


def test_data_cleansing(run):
    df = pl.DataFrame({"a": ["  Hé,llo  1 ", None, ""], "n": [1, None, None], "x": pl.Series([None] * 3, dtype=pl.String)})
    out = run("data_cleansing", {"columns": ["a", "n"], "trim_whitespace": True, "remove_punctuation": True, "remove_numbers": True, "string_case": "Uppercase",
                                 "replace_nulls_string": True, "replace_nulls_numeric": True, "remove_null_columns": True}, input=df)
    assert out.to_dict(as_series=False) == {"a": ["HÉLLO", "", ""], "n": [1, 0, 0]}
    assert run("data_cleansing", {"remove_null_rows": True}, input=df).height == 1


def test_imputation(run):
    df = pl.DataFrame({"g": ["a", "a", "b", "b"], "v": [1.0, None, 10.0, None], "t": ["x", "", "x", "y"]})
    assert run("imputation", {"columns": ["v"]}, input=df)["v"].to_list() == [1, 5.5, 10, 5.5]
    assert run("imputation", {"columns": ["v"], "group_by": ["g"]}, input=df)["v"].to_list() == [1, 1, 10, 10]
    assert run("imputation", {"columns": ["t"], "method": "mode"}, input=df)["t"].to_list() == ["x", "x", "x", "y"]
    assert run("imputation", {"columns": ["v"], "method": "interpolate"}, input=df)["v"].to_list() == [1, 5.5, 10, None]
    out = run("imputation", {"columns": ["v"], "method": "value", "value": "7", "add_flag": True}, input=df)
    assert out["v"].to_list() == [1, 7, 10, 7] and out["v_Filled"].to_list() == [False, True, False, True]


def test_record_id(run):
    out = run("record_id", {"starting_value": 5}, input=SALES)
    assert out["RecordID"].to_list() == list(range(5, 11)) and out.columns[0] == "RecordID"
    assert run("record_id", {"group_by": ["Rep"], "position": "last"}, input=SALES)["RecordID"].to_list() == [1, 1, 1, 1, 2, 1]


@pytest.mark.parametrize("kind, n, days", [("first_n", 2, [1, 2]), ("last_n", 2, [5, 6]), ("skip_n", 4, [5, 6]), ("every_n", 3, [1, 4]), ("first_percent", 50, [1, 2, 3])])
def test_sampling(run, kind, n, days):
    assert [d.day for d in run("sampling", {"sample_type": kind, "n_records": n}, input=SALES)["Day"]] == days


def test_random_sampling_repeats_with_a_seed(run):
    params = {"sample_type": "random_n", "n_records": 3, "seed": 1}
    assert_frame_equal(run("sampling", params, input=SALES), run("sampling", params, input=SALES))
    assert run("sampling", {**params, "n_records": 1, "group_by": ["Rep"]}, input=SALES).height == 5


def test_select_records(run):
    assert [d.day for d in run("select_records", {"ranges": "1-2\n5+"}, input=SALES)["Day"]] == [1, 2, 5, 6]


def test_rank(run):
    df = pl.DataFrame({"v": [10, 30, 30, 5]})
    assert run("rank", {"column": "v"}, input=df)["Rank"].to_list() == [3, 1, 1, 4]
    assert run("rank", {"column": "v", "ties": "dense", "order": "asc"}, input=df)["Rank"].to_list() == [2, 3, 3, 1]


def test_binning(run):
    df = pl.DataFrame({"v": [1, 2, 3, 4, 5, 6, 7, 100]})
    assert run("binning", {"column": "v"}, input=df)["Tile"].to_list() == [1, 1, 2, 2, 3, 3, 4, 4]
    assert run("binning", {"column": "v", "method": "equal_width", "tiles": 2}, input=df)["Tile"].n_unique() == 2
    out = run("binning", {"column": "v", "method": "custom", "breaks": "3, 7"}, input=df)["Tile"]
    assert out.n_unique() == 3 and out[1] != out[2] and out[5] != out[6]


def test_auto_field(run):
    out = run("auto_field", {"columns": ["a", "b", "zip"]}, input=pl.DataFrame({"a": ["1", "2"], "b": ["2026-01-05", "2026-01-06"], "zip": ["00123", "45678"]}))
    assert out.schema["a"].is_integer() and out.schema["b"] == pl.Date and out.schema["zip"] == pl.String


def test_multi_field_formula(run):
    out = run("multi_field_formula", {"columns": ["Units", "Price"], "expression": "[_CurrentField_] * 2", "copy": True}, input=SALES)
    assert out["New_Units"][0] == 20 and out["New_Price"][0] == 3 and out["Units"][0] == 10


def test_multi_row_formula(run):
    df = pl.DataFrame({"g": ["a", "a", "b"], "v": [1, 4, 9]})
    assert run("multi_row_formula", {"output_column": "d", "expression": "[v] - [Row-1:v]"}, input=df)["d"].to_list() == [None, 3, 5]
    assert run("multi_row_formula", {"output_column": "d", "expression": "[v] - [Row-1:v]", "group_by": ["g"], "outside": "zero"}, input=df)["d"].to_list() == [1, 3, 9]


def test_generate_rows(run):
    assert run("generate_rows", {"start": "1", "end": "5", "step": "2"})["Value"].to_list() == [1, 3, 5]
    out = run("generate_rows", {"kind": "dates", "start": "2026-01-31", "end": "2026-04-30", "unit": "month"})["Value"]
    assert out[0] == dt.date(2026, 1, 31) and out[1] == dt.date(2026, 2, 28)


def test_dynamic_rename(run):
    df = pl.DataFrame({" First Name ": ["h1"], "b": ["h2"]})
    assert run("dynamic_rename", {"mode": "first_row"}, input=pl.DataFrame({"a": ["x", "1"], "b": ["y", "2"]})).columns == ["x", "y"]
    assert run("dynamic_rename", {"mode": "prefix", "text": "p_"}, input=df).columns == ["p_ First Name ", "p_b"]
    assert "First" in run("dynamic_rename", {"mode": "clean"}, input=df).columns[0].title()


# -- join

def test_join(run):
    left = pl.DataFrame({"id": [1, 2, 3], "v": ["a", "b", "c"]})
    right = pl.DataFrame({"id": ["2", "3", "9"], "v": ["B", "C", "Z"]})
    keys = {"left_keys": ["id"], "right_keys": ["id"]}
    out = run("join", keys, left=left, right=right)
    assert out["J"].to_dict(as_series=False) == {"id": [2, 3], "v": ["b", "c"], "v_right": ["B", "C"]}
    assert out["L"]["id"].to_list() == [1] and out["R"]["id"].to_list() == ["9"]
    full = run("join", {**keys, "how": "full"}, left=left, right=right)["J"]
    assert sorted(full["id"].to_list()) == [1, 2, 3, 9]


def test_join_on_two_columns_and_null_keys(run):
    left = pl.DataFrame({"a": [1, 1, None], "b": ["x", "y", "z"]})
    right = pl.DataFrame({"c": [1, None], "d": ["y", "z"], "e": [7, 8]})
    out = run("join", {"left_keys": ["a", "b"], "right_keys": ["c", "d"]}, left=left, right=right)
    assert out["J"]["e"].to_list() == [7] and out["L"].height == 2 and out["R"].height == 1


def test_union_lines_up_columns_by_name(run):
    out = run("union", {}, input=[pl.DataFrame({"a": [1], "b": ["x"]}), pl.DataFrame({"b": ["y"], "a": [2.5]}), pl.DataFrame({"c": [True]})])
    assert out["a"].to_list() == [1, 2.5, None] and out["b"].to_list() == ["x", "y", None]


def test_append_fields(run):
    out = run("append_fields", {}, input=pl.DataFrame({"a": [1, 2]}), source=pl.DataFrame({"total": [9]}))
    assert out["total"].to_list() == [9, 9]


def test_find_replace(run):
    codes = pl.DataFrame({"code": ["N", "S"], "name": ["North", "South"]})
    df = pl.DataFrame({"r": ["N", "S", "X"]})
    assert run("find_replace", {"find_column": "r", "lookup_column": "code", "replace_column": "name"}, input=df, lookup=codes)["r"].to_list() == ["North", "South", "X"]
    out = run("find_replace", {"find_column": "r", "lookup_column": "code", "action": "append", "append_columns": ["name"]}, input=df, lookup=codes)
    assert out["name"].to_list() == ["North", "South", None]
    out = run("find_replace", {"find_column": "r", "lookup_column": "code", "replace_column": "name", "match": "any"}, input=pl.DataFrame({"r": ["to N now"]}), lookup=codes)
    assert out["r"].to_list() == ["to North now"]


# -- parse

def test_text_to_columns(run):
    df = pl.DataFrame({"t": ["a, b,c", "d", None]})
    out = run("text_to_columns", {"column": "t"}, input=df)
    assert out.columns[1:] == ["t1", "t2", "t3"] and out.row(0)[1:] == ("a", "b", "c") and out.row(1)[1:] == ("d", None, None)
    assert run("text_to_columns", {"column": "t", "max_columns": 2}, input=df).row(0)[-1].replace(" ", "") == "b,c"
    assert run("text_to_columns", {"column": "t", "mode": "rows"}, input=df).height == 5


def test_regex(run):
    df = pl.DataFrame({"p": ["555-1234", "none", None]})
    out = run("regex", {"column": "p", "pattern": r"(\d{3})-(\d{4})", "outputColumns": [{"name": "area", "type": "Int64"}, {"name": "num", "type": "String"}]}, input=df)
    assert out["area"].to_list() == [555, None, None] and out["num"][0] == "1234"
    assert run("regex", {"column": "p", "mode": "replace", "pattern": r"\d", "replacement": "#"}, input=df)["p"][0] == "###-####"
    assert run("regex", {"column": "p", "mode": "match", "pattern": "NONE", "ignore_case": True}, input=df)["p_Matched"].to_list() == [False, True, False]
    with pytest.raises(ValueError, match="not valid"):
        run("regex", {"column": "p", "pattern": "("}, input=df)


@pytest.mark.parametrize("text, fmt, expected", [
    (["2026-02-01", "bad"], "yyyy-MM-dd", [dt.date(2026, 2, 1), None]), (["25/12/2026"], "Auto-Infer", [dt.date(2026, 12, 25)]),
    (["12/25/2026"], "MM/dd/yyyy", [dt.date(2026, 12, 25)]), (["5 Jan 2026"], "dd MMM yyyy", [dt.date(2026, 1, 5)]),
    (["2026-02-01 13:45:00"], "yyyy-MM-dd HH:mm:ss", [dt.datetime(2026, 2, 1, 13, 45)]),
])
def test_datetime_parsing(run, text, fmt, expected):
    assert run("datetime", {"column": "d", "format": fmt}, input=pl.DataFrame({"d": text}))["d"].to_list() == expected


def test_datetime_to_text(run):
    out = run("datetime", {"column": "Day", "action": "Date/Time to String", "format": "dd/MM/yyyy", "output_column": "T"}, input=SALES)
    assert out["T"][0] == "01/01/2026"


def test_json_parse(run):
    df = pl.DataFrame({"id": [1, 2], "j": ['{"a": {"b": 5}, "c": "x"}', '{"a": {"b": 6}}']})
    out = run("json_parse", {"column": "j"}, input=df)
    assert 5 in out.row(0) and 6 in out.row(1) and out.height == 2


# -- transform

def test_summarize(run):
    acts = [{"column": "Rep", "action": "group_by"}] + [{"column": "Units", "action": a} for a in ("sum", "count", "mean", "max", "count_null")] + [{"column": "Region", "action": "concat"}]
    out = run("summarize", {"actions": acts}, input=SALES)
    assert out.filter(pl.col("Rep") == "Bob").row(0) == ("Bob", 70, 2, 35, 50, 0, "South, South")
    assert run("summarize", {"actions": [{"column": "Price", "action": "median"}]}, input=SALES).item() == 2.25


def test_pivot_unpivot_transpose(run):
    long = pl.DataFrame({"id": [1, 1, 2], "k": ["a", "b", "a"], "v": [5, 6, 7]})
    wide = run("pivot", {"index": ["id"], "columns": "k", "values": "v"}, input=long)
    assert wide.to_dict(as_series=False) == {"id": [1, 2], "a": [5, 7], "b": [6, None]} or wide["b"].to_list() == [6, 0]
    back = run("unpivot", {"id_vars": ["id"], "value_vars": ["a"]}, input=wide)
    assert back["value"].to_list() == [5, 7] and back["name"].to_list() == ["a", "a"]
    assert run("transpose", {"id_vars": ["id"]}, input=wide).height == 4


def test_running_total(run):
    df = pl.DataFrame({"g": ["a", "a", "b"], "v": [1, 3, 4]})
    assert run("running_total", {"columns": ["v"]}, input=df)["RunTot_v"].to_list() == [1, 4, 8]
    assert run("running_total", {"columns": ["v"], "group_by": ["g"]}, input=df)["RunTot_v"].to_list() == [1, 4, 4]
    assert run("running_total", {"columns": ["v"], "method": "percent"}, input=df)["Pct_v"].to_list() == [.125, .375, .5]
    assert run("running_total", {"columns": ["v"], "method": "percent_change"}, input=df)["PctChange_v"].to_list()[1] == 2


def test_count_and_weighted_average(run):
    assert run("count_records", {}, input=SALES).item() == 6 and run("count_records", {}, input=SALES.clear()).item() == 0
    out = run("weighted_average", {"value": "Price", "weight": "Units"}, input=SALES)
    assert out["WeightedAverage"][0] == pytest.approx((15 + 40 + 75 + 50 + 15) / 115)


# -- quality and investigation

def test_validate_data(run):
    df = pl.DataFrame({"id": [1, 2, 2], "mail": ["a@b.com", "bad", None], "age": [30, 200, 40]})
    rules = [{"column": "id", "check": "unique"}, {"column": "mail", "check": "email"}, {"column": "age", "check": "at_most", "value": "120"}, {"column": "mail", "check": "not_empty"},
             {"check": "expression", "value": "[age] > 0"}]
    out = run("validate_data", {"rules": rules}, input=df)
    assert out["pass"]["id"].to_list() == [1] and out["fail"].height == 2
    assert out["summary"]["Failed"].to_list() == [2, 1, 1, 1, 0]
    assert "age is at most 120" in out["fail"]["Failed_Rules"][0]
    with pytest.raises(RuntimeError, match="2 rows failed"):
        run("validate_data", {"rules": rules, "stop": True}, input=df)


def test_outliers(run):
    df = pl.DataFrame({"v": [10, 11, 12, 11, 10, 12, 500, None]})
    for method in ("iqr", "mad"):
        out = run("outliers", {"columns": ["v"], "method": method}, input=df)
        assert out["outlier"]["v"].to_list() == [500] and out["normal"].height == 7


def test_fuzzy_match(run):
    a = pl.DataFrame({"name": ["Acme Ltd", "Zebra Co", None]})
    b = pl.DataFrame({"company": ["ACME  ltd.", "Other"], "id": [7, 8]})
    out = run("fuzzy_match", {"column": "name", "lookup_column": "company"}, input=a, lookup=b)
    assert out["output"].select("name", "id").rows() == [("Acme Ltd", 7)] and out["unmatched"]["name"].to_list() == ["Zebra Co", None]
    inside = run("fuzzy_match", {"column": "name"}, input=pl.DataFrame({"name": ["Jon Smith", "Smith Jon", "Kay"]}))
    assert inside["output"].height == 1 and inside["unmatched"]["name"].to_list() == ["Kay"]


def test_mask_data(run):
    df = pl.DataFrame({"mail": ["ann@x.org", None], "card": ["4111111111111234", "123"], "born": [dt.date(1990, 5, 1), None]})
    assert run("mask_data", {"columns": ["mail"], "method": "email"}, input=df)["mail"].to_list() == ["a***@x.org", None]
    assert run("mask_data", {"columns": ["card"]}, input=df)["card"].to_list() == ["*" * 12 + "1234", "***"]
    assert run("mask_data", {"columns": ["born"], "method": "generalise"}, input=df)["born"].to_list() == [1990, None]
    a, b = (run("mask_data", {"columns": ["mail"], "method": "hash", "secret": s}, input=df)["mail"][0] for s in ("one", "two"))
    assert a != b and len(a) == 16 and a == run("mask_data", {"columns": ["mail"], "method": "hash", "secret": "one"}, input=df)["mail"][0]
    with pytest.raises(ValueError, match="secret"):
        run("mask_data", {"columns": ["mail"], "method": "hash"}, input=df)


def test_profiles(run):
    info = run("fieldInfo", {}, input=SALES)
    assert info["Null_Count"].to_list() == [1, 0, 1, 0, 0]
    profile = run("data_profiler", {}, input=SALES)
    assert profile.filter(pl.col("Column") == "Units")["Mean"][0] == 23 and profile.filter(pl.col("Column") == "Rep")["Most_Common"][0] == "Bob"
    freq = run("frequency_table", {"columns": ["Region"]}, input=SALES)
    assert freq["Count"].sum() == 6 and freq["Cumulative_Percent"][-1] == 100


def test_llm_chunker_and_browse(run):
    out = run("llm_chunker", {"chunk_size": 4, "columns_to_chunk": ["Rep"]}, input=SALES)
    assert out.height == 2
    run("browse", {}, input=SALES)


def test_text_input(run):
    out = run("textInput", {"textContent": "id\tcost\n1\t$1,200.50\n2\t$3.00"})
    assert out["cost"].to_list() == [1200.5, 3]


def test_python_code(run):
    out = run("python_code", {"code": "print('hi')\ndf_out = df.with_columns((pl.col('Units') * 2).alias('Twice'))"}, input=SALES)
    assert out["Twice"][0] == 20 and "hi" in run.logs
    with pytest.raises(RuntimeError, match="Line 2: ZeroDivisionError"):
        run("python_code", {"code": "x = 1\n1/0"}, input=SALES)
    with pytest.raises(RuntimeError, match="stopped after 1 seconds"):
        run("python_code", {"code": "import time\ntime.sleep(30)", "timeout": 1}, input=SALES)


# -- charts and reports

CHARTS = ["bar", "barh", "line", "area", "scatter", "histogram", "box", "violin", "pie", "heatmap", "treemap", "funnel", "waterfall", "sankey", "scatter_3d"]


@pytest.mark.parametrize("kind", CHARTS)
def test_every_chart_type(run, kind):
    number_x = kind in ("scatter", "scatter_3d", "histogram")
    out = run("visualization", {"chartType": kind, "xAxis": "Price" if number_x else "Region", "yAxis": "Rep" if kind in ("heatmap", "sankey") else "Units", "zAxis": "Units", "title": "Sales"}, input=SALES)
    html = out["__loomflow_html_payload__"][0]
    assert "plotly" in html.lower() and "Sales" in html


@pytest.mark.parametrize("kind", ["bar", "barh", "line", "area"])
def test_charts_of_rows_that_are_already_totals(run, kind):
    out = run("visualization", {"chartType": kind, "xAxis": "Region", "yAxis": "Units", "colorBy": "Rep", "aggregation": "none"}, input=SALES)
    assert "plotly" in out["__loomflow_html_payload__"][0]


def test_report_escapes_script_tags(run):
    out = run("reportBuilder", {"markdownColumn": "m", "reportTitle": "Q1"}, input=pl.DataFrame({"m": ["# Hello\n\n**bold**", "<script>alert(1)</script>"]}))
    html = out["__loomflow_html_payload__"][0]
    assert "<strong>bold</strong>" in html and "Q1" in html and "<script>alert(1)</script>" not in html


# -- edge cases shared by every tool

TABLE_TOOLS = {
    "filter": {"conditions": [cond("Units", ">", "1")]}, "select": {}, "formula": {"formulas": [{"output_column": "x", "expression": "[Units] + 1"}]}, "sort": {"rules": [{"column": "Units"}]},
    "unique": {"columns": ["Rep"]}, "data_cleansing": {"columns": ["Rep", "Units"], "trim_whitespace": True}, "imputation": {"columns": ["Units"]}, "record_id": {}, "sampling": {}, "select_records": {},
    "rank": {"column": "Units"}, "binning": {"column": "Units"}, "auto_field": {"columns": ["Rep"]}, "multi_field_formula": {"columns": ["Units"], "expression": "[_CurrentField_]+1"},
    "multi_row_formula": {"expression": "[Row-1:Units]"}, "text_to_columns": {"column": "Rep"}, "regex": {"column": "Rep", "pattern": "(.)"}, "datetime": {"column": "Rep"}, "json_parse": {"column": "Rep"},
    "summarize": {"actions": [{"column": "Rep", "action": "group_by"}, {"column": "Units", "action": "sum"}]}, "pivot": {"index": ["Rep"], "columns": "Region", "values": "Units"},
    "unpivot": {"id_vars": ["Rep"], "value_vars": ["Units"]}, "transpose": {"id_vars": ["Rep"]}, "running_total": {"columns": ["Units"]}, "count_records": {},
    "weighted_average": {"value": "Price", "weight": "Units"}, "validate_data": {"rules": [{"column": "Rep", "check": "unique"}]}, "outliers": {"columns": ["Units"]}, "fuzzy_match": {"column": "Rep"},
    "mask_data": {"columns": ["Rep"]}, "fieldInfo": {}, "data_profiler": {}, "frequency_table": {"columns": ["Rep"]}, "correlation": {}, "create_samples": {}, "dynamic_rename": {}, "llm_chunker": {"columns_to_chunk": ["Rep"]},
    "browse": {}, "visualization": {"xAxis": "Region", "yAxis": "Units"},
}


@pytest.mark.parametrize("tool", TABLE_TOOLS)
def test_tools_cope_with_no_rows(run, tool):
    if tool == "visualization":
        with pytest.raises(ValueError, match="no rows to draw"):
            run(tool, TABLE_TOOLS[tool], input=SALES.clear())
        return
    run(tool, TABLE_TOOLS[tool], input=SALES.clear())


@pytest.mark.parametrize("tool", [t for t in TABLE_TOOLS if t not in ("browse", "count_records")])
def test_tools_leave_their_input_alone(run, tool):
    if tool in ("datetime", "json_parse"):
        pytest.skip("needs its own data")
    before = SALES.clone()
    run(tool, TABLE_TOOLS[tool], input=SALES)
    assert_frame_equal(SALES, before)
