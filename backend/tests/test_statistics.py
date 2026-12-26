"""Statistics and data science tools, checked against scipy, scikit-learn and known datasets."""
import datetime as dt

import numpy as np
import polars as pl
import pytest
from scipy import stats

rng = np.random.default_rng(7)
A, B = rng.normal(10, 2, 60), rng.normal(12, 3, 50)
TWO = pl.DataFrame({"g": ["a"] * 60 + ["b"] * 50, "v": np.concatenate([A, B])})


def answers(df):
    return dict(df.rows())


def test_two_group_tests_match_scipy(run):
    out = answers(run("hypothesis_test", {"test": "two_groups", "value": "v", "group": "g"}, input=TWO))
    expected = stats.ttest_ind(A, B, equal_var=False)
    assert out["t"] == f"{expected.statistic:.4g}" and out["Answer"].startswith("Yes")
    out = answers(run("hypothesis_test", {"test": "rank_groups", "value": "v", "group": "g"}, input=TWO))
    assert out["U"] == f"{stats.mannwhitneyu(A, B).statistic:.4g}"
    out = answers(run("hypothesis_test", {"test": "many_groups", "value": "v", "group": "g"}, input=TWO))
    assert out["F"] == f"{stats.f_oneway(A, B).statistic:.4g}"


def test_same_group_twice_is_not_a_difference(run):
    same = pl.DataFrame({"g": ["a"] * 60 + ["b"] * 60, "v": np.concatenate([A, A])})
    out = answers(run("hypothesis_test", {"test": "two_groups", "value": "v", "group": "g"}, input=same))
    assert out["Answer"].startswith("No: there is no evidence")


def test_paired_one_sample_and_normality(run):
    df = pl.DataFrame({"before": A[:50], "after": B, "skewed": rng.exponential(1, 50)})
    out = answers(run("hypothesis_test", {"test": "paired", "value": "before", "value_2": "after"}, input=df))
    assert out["t"] == f"{stats.ttest_rel(B, A[:50]).statistic:.4g}"
    out = answers(run("hypothesis_test", {"test": "one_sample", "value": "before", "target": 10}, input=df))
    assert out["t"] == f"{stats.ttest_1samp(A[:50], 10).statistic:.4g}"
    assert answers(run("hypothesis_test", {"test": "normal", "value": "skewed"}, input=df))["Answer"].startswith("No: 'skewed' is not bell-shaped")
    assert answers(run("hypothesis_test", {"test": "normal", "value": "before"}, input=df))["Answer"].startswith("Yes")


def test_chi_square_matches_scipy(run):
    table = np.array([[30, 10], [15, 25]])
    rows = [(a, b) for i, a in enumerate("xy") for j, b in enumerate("pq") for _ in range(table[i, j])]
    out = answers(run("hypothesis_test", {"test": "categories", "group": "a", "group_2": "b"}, input=pl.DataFrame(rows, schema=["a", "b"], orient="row")))
    assert out["Chi-square"] == f"{stats.chi2_contingency(table).statistic:.4g}" and "are linked" in out["Answer"]


def test_correlation(run):
    x = np.arange(20.0)
    df = pl.DataFrame({"x": x, "double": x * 2, "curve": x ** 3, "same": [1.0] * 20, "noise": rng.normal(size=20)})
    out = run("correlation", {}, input=df)
    pair = {(a, b): r for a, b, r, *_ in out["pairs"].rows()}
    assert pair["x", "double"] == pytest.approx(1) and pair["x", "same"] is None
    assert pair["x", "noise"] == pytest.approx(stats.pearsonr(x, df["noise"].to_numpy()).statistic)
    spearman = run("correlation", {"method": "spearman", "columns": ["x", "curve"]}, input=df)["pairs"]
    assert spearman["Correlation"][0] == pytest.approx(1)


def test_create_samples(run):
    df = pl.DataFrame({"id": range(100), "k": ["yes"] * 20 + ["no"] * 80})
    out = run("create_samples", {"train": 70, "test": 20, "stratify": "k"}, input=df)
    assert [out[k].height for k in ("estimation", "validation", "holdout")] == [70, 20, 10]
    assert out["estimation"].filter(pl.col("k") == "yes").height == 14
    assert len(set(out["estimation"]["id"]) | set(out["validation"]["id"]) | set(out["holdout"]["id"])) == 100


@pytest.fixture(scope="module")
def iris():
    from sklearn.datasets import load_iris
    data = load_iris(as_frame=True)
    return pl.from_pandas(data.frame.drop(columns="target")).with_columns(pl.Series("species", [str(data.target_names[t]) for t in data.target]))


@pytest.mark.parametrize("model", ["forest", "boosting", "linear", "tree"])
def test_predict_a_category(run, iris, model):
    out = run("predict", {"target": "species", "model": model}, input=iris)
    metrics = answers(out["metrics"])
    assert metrics["Accuracy"] > .88 and out["predictions"].height == 38
    assert "petal" in out["importance"]["Column"][0]
    # The reported accuracy has to be the accuracy of the predictions it hands over.
    p = out["predictions"]
    assert (p["species"] == p["Predicted_species"]).mean() == pytest.approx(metrics["Accuracy"], abs=1e-6)


@pytest.mark.parametrize("model", ["forest", "boosting", "linear", "tree"])
def test_predict_a_number(run, model):
    n = 400
    size, city, noise = rng.uniform(50, 200, n), rng.choice(["Pune", "Oslo"], n), rng.normal(0, 5, n)
    df = pl.DataFrame({"id": [f"H{i}" for i in range(n)], "size": size, "city": city, "price": size * 3 + (city == "Oslo") * 100 + noise})
    new = pl.DataFrame({"id": ["n1", "n2"], "size": [100.0, None], "city": ["Oslo", "Unseen"]})
    out = run("predict", {"target": "price", "model": model}, input=df, score=new)
    metrics = answers(out["metrics"])
    assert metrics["R² (1 is perfect, 0 is no better than the average)"] > .95
    assert out["predictions"]["Predicted_price"][0] == pytest.approx(400, abs=25) and out["predictions"]["Predicted_price"][1] is not None
    assert "Left out id" in run.logs
    if model == "linear":
        effect = dict(out["importance"].select("Column", "Effect_Per_Unit").rows())
        assert effect["size"] == pytest.approx(3, abs=.05)


def test_predict_warns_when_the_model_is_useless(run):
    # Its own numbers, because noise from the shared generator depends on which tests ran before and is sometimes predictable by luck.
    rng = np.random.default_rng(0)
    df = pl.DataFrame({"x": rng.normal(size=200), "y": rng.normal(size=200)})
    run("predict", {"target": "y", "model": "tree"}, input=df)
    assert "no better than a simple guess" in run.logs


def test_predict_copes_with_awkward_data(run, iris):
    with pytest.raises(ValueError, match="at least 10"):
        run("predict", {"target": "species"}, input=iris.head(5))
    with pytest.raises(ValueError, match="only one value"):
        run("predict", {"target": "species"}, input=iris.head(40))
    rare = pl.concat([iris.head(60), iris.tail(1)])
    assert run("predict", {"target": "species"}, input=rare)["predictions"].height > 0
    gaps = iris.with_columns(pl.lit(None, dtype=pl.Float64).alias("empty"), pl.lit(dt.date(2026, 1, 1)).alias("day"), pl.Series("flag", [True, None, False] * 50))
    assert run("predict", {"target": "species"}, input=gaps, score=gaps.drop("species").head(3))["predictions"].height == 3
    assert run("predict", {"target": "species"}, input=gaps, score=gaps.clear())["predictions"].height == 0


def test_evaluate(run):
    df = pl.DataFrame({"a": ["y", "y", "n", "n"], "p": ["y", "n", "n", "n"]})
    out = run("evaluate", {"actual": "a", "predicted": "p"}, input=df)
    assert answers(out["metrics"])["Accuracy"] == .75
    assert out["confusion"].to_dict(as_series=False) == {"Actual": ["n", "y"], "Predicted n": [2, 1], "Predicted y": [0, 1]}
    out = run("evaluate", {"actual": "a", "predicted": "p", "task": "regression"}, input=pl.DataFrame({"a": [10, 20], "p": [12, 16]}))
    assert answers(out["metrics"])["Average error (MAE)"] == 3 and answers(out["metrics"])["Average error in percent (MAPE)"] == pytest.approx(20)


def test_clustering_finds_the_real_groups(run):
    points = np.concatenate([rng.normal((0, 0), .3, (50, 2)), rng.normal((5, 5), .3, (30, 2)), rng.normal((0, 5), .3, (20, 2))])
    df = pl.DataFrame({"x": points[:, 0], "y": points[:, 1] * 1000}).vstack(pl.DataFrame({"x": [None], "y": [1.0]}, schema={"x": pl.Float64, "y": pl.Float64}))
    out = run("clustering", {"columns": ["x", "y"]}, input=df)
    assert out["summary"]["Rows"].to_list() == [50, 30, 20] and out["output"]["Group"][-1] is None
    assert run("clustering", {"columns": ["x", "y"], "clusters": 2}, input=df)["summary"].height == 2


def test_forecast_learns_trend_and_season(run):
    n = 60
    months = pl.date_range(dt.date(2020, 1, 1), dt.date(2024, 12, 1), "1mo", eager=True)
    t = np.arange(n + 12)
    truth = 100 + 2 * t + 20 * np.sin(t * 2 * np.pi / 12)
    out = run("forecast", {"date": "m", "value": "v"}, input=pl.DataFrame({"m": months, "v": truth[:n] + rng.normal(0, 1, n)}))
    future = out["output"].filter(pl.col("Type") == "Forecast")
    assert future.height == 12 and future["m"][0] == dt.date(2025, 1, 1) and future["m"][-1] == dt.date(2025, 12, 1)
    assert np.abs(future["Value"].to_numpy() - truth[n:]).mean() < 5
    assert (future["Low_95"] <= future["Value"]).all() and (future["Value"] <= future["High_95"]).all()


@pytest.mark.parametrize("unit, step", [("day", "1d"), ("week", "1w"), ("quarter", "1q"), ("year", "1y")])
def test_forecast_units_and_gaps(run, unit, step):
    dates = pl.date_range(dt.date(2000, 1, 3), None, step, eager=True) if False else pl.select(pl.lit(dt.date(2000, 1, 3)).dt.offset_by(pl.format("{}" + step[1:], pl.int_range(20)))).to_series()
    df = pl.DataFrame({"d": dates, "v": np.linspace(10, 50, 20)}).filter(pl.int_range(pl.len()) != 7)
    out = run("forecast", {"date": "d", "value": "v", "unit": unit, "periods": 3}, input=df)
    future = out["output"].filter(pl.col("Type") == "Forecast")
    assert future.height == 3 and future["Value"][-1] == pytest.approx(56.3, abs=4)
    assert "1 " + unit in run.logs
