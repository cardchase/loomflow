import warnings
from typing import Any, Dict

import numpy as np
import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils import ml
from app.utils.dtypes import is_numeric

UNITS = {"day": ("1d", 7), "week": ("1w", 52), "month": ("1mo", 12), "quarter": ("1q", 4), "year": ("1y", 1)}


class ForecastNode(BaseNode):
    MANIFEST = {
        "id": "forecast", "name": "Forecast", "category": "datascience", "icon": "ChartLine",
        "description": "Predict future values from past ones, with a likely range. Tested on the most recent periods, so you can see how far off it was.",
        "outputs": [{"id": "output", "label": "History and forecast", "short": "F"}, {"id": "metrics", "label": "Accuracy", "short": "A"}],
        "ui_schema": [
            {"field": "date", "type": "column_select", "label": "Date Column", "default": "", "required": True},
            {"field": "value", "type": "column_select", "label": "Value to Forecast", "default": "", "required": True},
            {"field": "unit", "type": "select", "label": "Work In", "options": [{"label": f"{u.capitalize()}s", "value": u} for u in UNITS], "default": "month"},
            {"field": "combine", "type": "select", "label": "Several Rows in One Period", "default": "sum", "options": [{"label": "Add them up", "value": "sum"}, {"label": "Average them", "value": "mean"}, {"label": "Use the last", "value": "last"}]},
            {"field": "gaps", "type": "select", "label": "Periods With No Rows", "default": "interpolate", "options": [{"label": "Fill in between neighbours", "value": "interpolate"}, {"label": "Count as 0", "value": "zero"}]},
            {"field": "periods", "type": "number", "label": "Periods Ahead", "default": 12, "min": 1, "max": 1000},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> Dict[str, pl.DataFrame]:
        df = self.input_frame(inputs)
        date, value, unit = self.text("date"), self.text("value"), self.text("unit", "month")
        if not date or not value:
            raise ConfigurationError("Choose a date and a value column.")
        self.require_columns(df, [date, value])
        if not (df.schema[date] == pl.Date or isinstance(df.schema[date], pl.Datetime)):
            raise ConfigurationError(f"'{date}' is not a date. Convert it with a Date Time tool first.")
        if not is_numeric(df.schema[value]):
            raise ConfigurationError(f"'{value}' is not a number.")
        step, season = UNITS[unit]
        ahead = int(self.number("periods", 12, minimum=1))
        how = self.text("combine", "sum")
        table = (df.select(pl.col(date).cast(pl.Date).dt.truncate(step).alias("d"), pl.col(date).alias("o"), pl.col(value).cast(pl.Float64).fill_nan(None).alias("v"))
                 .drop_nulls().sort("o", maintain_order=True).group_by("d", maintain_order=True).agg(getattr(pl.col("v"), how)()))
        ml.check_rows(table.height, 6)
        full = pl.DataFrame({"d": pl.date_range(table["d"][0], table["d"][-1], step, eager=True)}).join(table, on="d", how="left", maintain_order="left")
        gaps = full["v"].null_count()
        if gaps:
            zero = self.text("gaps") == "zero"
            self.log(f"{gaps} {unit}s have no rows and were {'counted as 0' if zero else 'filled in between their neighbours'}.")
            full = full.with_columns(pl.col("v").fill_null(0.0) if zero else pl.col("v").interpolate())
        y = full["v"].to_numpy()

        # Try each method on the latest periods it has not seen, and use the one that comes closest.
        test = max(1, min(ahead, len(y) // 4))
        train, held = y[:-test], y[-test:]
        errors = {}
        for name in self._methods(len(train), season):
            self.check_cancelled()
            try:
                errors[name] = float(np.abs(self._run(name, train, test, season)[0] - held).mean())
            except Exception:
                continue
        name = min(errors, key=errors.get)
        checked = self._run(name, train, test, season)[0]
        middle, spread = self._run(name, y, ahead, season)
        rows = [r for r in ml.regression_metrics(held, checked) if "R²" not in r[0]]
        rows += [("For comparison: average error if you repeat the last value", errors["Same as the last value"]), (f"Tested on the last {test} {unit}s", float(test))]
        self.log(f"Method: {name}. On the last {test} {unit}s it was off by {errors[name]:,.4g} on average.")
        if len(y) < 2 * season and season > 1:
            self.log(f"There are {len(y)} {unit}s of history. With {2 * season} or more, it can also learn the yearly or weekly pattern.")
        future = pl.date_range(full["d"][-1], full["d"].tail(1).dt.offset_by(f"{ahead}{step[1:]}")[0], step, eager=True)[1:]
        wide = 1.96 * spread
        floor = 0.0 if y.min() >= 0 else -np.inf
        out = pl.concat([
            full.select(pl.col("d").alias(date), pl.col("v").alias("Value"), pl.lit("Actual").alias("Type"), pl.lit(None, dtype=pl.Float64).alias("Low_95"), pl.lit(None, dtype=pl.Float64).alias("High_95")),
            pl.DataFrame({date: future, "Value": np.maximum(middle, floor), "Type": ["Forecast"] * ahead, "Low_95": np.maximum(middle - wide, floor), "High_95": np.maximum(middle + wide, floor)})])
        return {"output": out, "metrics": ml.metrics_frame(rows)}

    @staticmethod
    def _methods(n: int, season: int) -> list:
        out = ["Same as the last value", "Trend", "Damped trend"]
        if season > 1 and n > season:
            out.append("Same as last season")
        if season > 1 and n >= 2 * season + 2:
            out += ["Season", "Trend and season"]
        return out

    @staticmethod
    def _run(name: str, y: np.ndarray, ahead: int, season: int) -> tuple:
        """Returns the forecast and its standard error for each step."""
        steps = np.arange(1, ahead + 1)
        if name == "Same as the last value":
            return np.full(ahead, y[-1]), np.diff(y).std(ddof=1) * np.sqrt(steps) if len(y) > 2 else np.zeros(ahead)
        if name == "Same as last season":
            gaps = y[season:] - y[:-season]
            return y[-season:][(steps - 1) % season], np.sqrt((gaps ** 2).mean()) * np.sqrt((steps - 1) // season + 1)
        from statsmodels.tsa.statespace.exponential_smoothing import ExponentialSmoothing
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit = ExponentialSmoothing(y, trend=name != "Season", damped_trend="Damped" in name, seasonal=season if "eason" in name else None,
                                       initialization_method="heuristic" if len(y) >= 10 else "estimated").fit(disp=False)
        result = fit.get_forecast(ahead)
        if not np.isfinite(result.predicted_mean).all():
            raise ValueError("no fit")
        return np.asarray(result.predicted_mean), np.nan_to_num(np.asarray(result.se_mean))
