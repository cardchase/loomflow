"""The two tools in the sandbox folder, which people copy to start their own."""
import polars as pl
import pytest

from app.registry import get_class

GAMES = pl.DataFrame({
    "Shots": [3, 8, 2, 9, 4, 7, 1, 10, None, 6] * 4,
    "Team": ["Red", "Blue"] * 20,
    "Goals": ([0.0, 3.0, 0.0, 3.0, 1.0, 2.0, 0.0, 4.0, 2.0, None]) * 4,
    "Result": (["Loss", "Win", "Loss", "Win", "Loss", "Win", "Loss", "Win", "Win", None]) * 4,
})


def test_starter_tool(run):
    assert run("SandboxTool", {"sandbox_param": "Hi"}, input=GAMES)["Greeting"].unique().to_list() == ["Hi"]


@pytest.mark.parametrize("algorithm", next(
    field["options"] for field in get_class("PredictorTool").MANIFEST["ui_schema"] if field["field"] == "algorithm"))
def test_predictor(run, algorithm):
    out = run("PredictorTool", {"targets": "Goals, Result", "features": "Shots, Team", "algorithm": algorithm}, input=GAMES)["output"]
    assert out.height == GAMES.height
    assert out["PRED_Goals"].null_count() == 0
    known = out.filter(pl.col("Result").is_not_null())
    assert (known["PRED_Result"] == known["Result"]).mean() > 0.8


@pytest.mark.parametrize("handling", next(
    field["options"] for field in get_class("PredictorTool").MANIFEST["ui_schema"] if field["field"] == "null_handling"))
def test_predictor_missing_values(run, handling):
    out = run("PredictorTool", {"targets": "Goals", "features": "Shots, Team", "algorithm": "Random Forest", "null_handling": handling}, input=GAMES)["output"]
    assert out.height == (36 if handling.startswith("Drop") else 40)
