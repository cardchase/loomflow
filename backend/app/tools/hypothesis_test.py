from typing import Any, Dict, List

import numpy as np
import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import is_numeric

TESTS = [("two_groups", "Is the average different between two groups? (Welch t-test)"), ("many_groups", "Is the average different between several groups? (ANOVA)"),
         ("paired", "Did it change between two columns? (paired t-test)"), ("one_sample", "Is the average different from a number? (one-sample t-test)"),
         ("rank_groups", "Two groups, data not bell-shaped (Mann-Whitney)"), ("categories", "Are two categories linked? (chi-square)"),
         ("normal", "Is the data bell-shaped? (Shapiro-Wilk)")]
SCHEMA = {"Measure": pl.String, "Result": pl.String}


def _share(p: float) -> str:
    return "less than 0.1%" if p < 0.001 else f"{p:.1%}"


class HypothesisTestNode(BaseNode):
    MANIFEST = {
        "id": "hypothesis_test", "name": "Hypothesis Test", "category": "investigation", "icon": "FlaskConical",
        "description": "Check whether a difference is real or could be chance. The result is written in plain words.",
        "ui_schema": [
            {"field": "test", "type": "select", "label": "Question", "options": [{"label": n, "value": v} for v, n in TESTS], "default": "two_groups"},
            {"field": "value", "type": "column_select", "label": "Number Column", "default": "", "show_if": {"test": ["two_groups", "many_groups", "paired", "one_sample", "rank_groups", "normal"]}},
            {"field": "value_2", "type": "column_select", "label": "Second Number Column", "default": "", "show_if": {"test": ["paired"]}},
            {"field": "group", "type": "column_select", "label": "Group Column", "default": "", "show_if": {"test": ["two_groups", "many_groups", "rank_groups", "categories"]}},
            {"field": "group_2", "type": "column_select", "label": "Second Category Column", "default": "", "show_if": {"test": ["categories"]}},
            {"field": "target", "type": "number", "label": "Compare With", "default": 0, "show_if": {"test": ["one_sample"]}},
            {"field": "alpha", "type": "select", "label": "Confidence", "default": "0.05", "options": [{"label": "90%", "value": "0.10"}, {"label": "95%", "value": "0.05"}, {"label": "99%", "value": "0.01"}]},
        ],
    }

    def _numbers(self, df: pl.DataFrame, name: str) -> str:
        column = self.text(name)
        if not column:
            raise ConfigurationError("Choose the number column.")
        self.require_columns(df, [column])
        if not is_numeric(df.schema[column]):
            raise ConfigurationError(f"'{column}' is not a number.")
        return column

    def _groups(self, df: pl.DataFrame, value: str) -> Dict[str, np.ndarray]:
        group = self.text("group")
        if not group:
            raise ConfigurationError("Choose the group column.")
        self.require_columns(df, [group])
        clean = df.select(pl.col(group).cast(pl.String).alias("g"), pl.col(value).cast(pl.Float64).fill_nan(None).alias("v")).drop_nulls()
        out = {k[0]: part["v"].to_numpy() for k, part in clean.sort("g", maintain_order=True).partition_by("g", as_dict=True, maintain_order=True).items()}
        small = [k for k, v in out.items() if len(v) < 2]
        if small:
            raise ConfigurationError(f"These groups have fewer than 2 values: {', '.join(small[:5])}.")
        return out

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        from scipy import stats
        df, kind, alpha = self.input_frame(inputs), self.text("test", "two_groups"), float(self.text("alpha", "0.05"))
        rows: List[tuple] = []
        say = lambda name, value: rows.append((name, f"{value:.4g}" if isinstance(value, float) else str(value)))

        if kind == "categories":
            a, b = self.text("group"), self.text("group_2")
            if not a or not b or a == b:
                raise ConfigurationError("Choose two different category columns.")
            self.require_columns(df, [a, b])
            pairs = df.select(pl.col(a).cast(pl.String).alias("a"), pl.col(b).cast(pl.String).alias("b")).drop_nulls()
            table = pairs.group_by("a", "b", maintain_order=True).len().pivot(on="b", index="a", values="len").fill_null(0)
            counts = table.drop("a").to_numpy() if table.width > 1 else np.zeros((0, 0))
            if min(counts.shape) < 2:
                raise ConfigurationError("Each column needs at least two different values.")
            result = stats.chi2_contingency(counts)
            p, linked = float(result.pvalue), f"'{a}' and '{b}' are linked"
            against = f"no evidence that '{a}' and '{b}' are linked"
            say("Rows used", int(counts.sum())), say("Chi-square", float(result.statistic)), say("Degrees of freedom", int(result.dof))
            say("Strength of the link (Cramér's V, 0 to 1)", float(np.sqrt(result.statistic / (counts.sum() * (min(counts.shape) - 1)))) if result.dof > 1
                else float(np.sqrt(stats.chi2_contingency(counts, correction=False).statistic / counts.sum())))
            if (result.expected_freq < 5).mean() > .2:
                say("Caution", "Many combinations have very few rows, so this result is only a rough guide.")
        elif kind == "normal":
            column = self._numbers(df, "value")
            x = df[column].cast(pl.Float64).fill_nan(None).drop_nulls().to_numpy()
            if len(x) < 3 or np.ptp(x) == 0:
                raise ConfigurationError("This test needs at least 3 different values.")
            if len(x) > 5000:
                self.log("The test works on up to 5,000 rows, so a random sample was used.")
                x = np.random.default_rng(0).choice(x, 5000, replace=False)
            result = stats.shapiro(x)
            p, linked, against = float(result.pvalue), f"'{column}' is not bell-shaped", f"'{column}' is close enough to bell-shaped"
            say("Rows used", len(x)), say("Shapiro-Wilk W", float(result.statistic)), say("Skewness", float(stats.skew(x))), say("Excess kurtosis", float(stats.kurtosis(x)))
        elif kind in ("paired", "one_sample"):
            column = self._numbers(df, "value")
            if kind == "paired":
                second = self._numbers(df, "value_2")
                pair = df.select(pl.col(column).cast(pl.Float64).fill_nan(None).alias("a"), pl.col(second).cast(pl.Float64).fill_nan(None).alias("b")).drop_nulls()
                change, target = (pair["b"] - pair["a"]).to_numpy(), 0.0
                linked, against = f"'{second}' is different from '{column}'", f"no evidence of a change from '{column}' to '{second}'"
                name = "Average change"
            else:
                change, target = df[column].cast(pl.Float64).fill_nan(None).drop_nulls().to_numpy(), self.number("target", 0)
                linked, against, name = f"the average of '{column}' is different from {target:g}", f"no evidence that the average of '{column}' differs from {target:g}", "Average"
            if len(change) < 2 or np.ptp(change) == 0:
                raise ConfigurationError("This test needs at least 2 rows whose values are not all the same.")
            result = stats.ttest_1samp(change, target)
            low, high = result.confidence_interval(1 - alpha)
            p = float(result.pvalue)
            say("Rows used", len(change)), say(name, float(change.mean())), say(f"{1 - alpha:.0%} range for it", f"{low:.4g} to {high:.4g}"), say("t", float(result.statistic))
            say("Effect size (Cohen's d)", float((change.mean() - target) / change.std(ddof=1)))
        else:
            column = self._numbers(df, "value")
            groups = self._groups(df, column)
            if kind == "many_groups":
                if len(groups) < 2:
                    raise ConfigurationError("This test needs at least two groups.")
                if sum(np.ptp(v) for v in groups.values()) == 0:
                    raise ConfigurationError("Every value inside each group is the same, so the test can't be run.")
                result = stats.f_oneway(*groups.values())
                everything = np.concatenate(list(groups.values()))
                between = sum(len(v) * (v.mean() - everything.mean()) ** 2 for v in groups.values())
                p, linked, against = float(result.pvalue), f"at least one group has a different average '{column}'", f"no evidence that the average '{column}' differs between groups"
                say("F", float(result.statistic)), say("Share of variation explained by the groups (eta²)", float(between / ((everything - everything.mean()) ** 2).sum()))
            else:
                if len(groups) != 2:
                    raise ConfigurationError(f"This test compares two groups, but '{self.text('group')}' has {len(groups)}. Filter to two, or use the test for several groups.")
                (na, a), (nb, b) = groups.items()
                linked, against = f"'{column}' is different between {na} and {nb}", f"no evidence that '{column}' differs between {na} and {nb}"
                if kind == "two_groups":
                    if np.ptp(a) == 0 and np.ptp(b) == 0:
                        raise ConfigurationError("Every value inside each group is the same, so the test can't be run.")
                    result = stats.ttest_ind(a, b, equal_var=False)
                    low, high = result.confidence_interval(1 - alpha)
                    spread = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
                    say(f"Difference ({na} minus {nb})", float(a.mean() - b.mean())), say(f"{1 - alpha:.0%} range for it", f"{low:.4g} to {high:.4g}")
                    say("t", float(result.statistic)), say("Effect size (Cohen's d)", float((a.mean() - b.mean()) / spread))
                else:
                    result = stats.mannwhitneyu(a, b)
                    say("U", float(result.statistic)), say(f"Chance that a {na} value beats a {nb} value", float(result.statistic / (len(a) * len(b))))
                p = float(result.pvalue)
            for name, v in groups.items():
                say(f"{name}: rows, average, median", f"{len(v)}, {v.mean():.4g}, {np.median(v):.4g}")
        real = p < alpha
        verdict = f"Yes: {linked}." if real else f"No: there is {against}." if against.startswith("no evidence") else f"No: {against}."
        if kind == "normal":
            verdict = f"No: {linked}." if real else f"Yes: {against}."
        head = [("Answer", verdict), ("P-value", f"{p:.4g}" if p >= 1e-4 else "less than 0.0001"),
                ("What the p-value means", f"If there were really no difference, a result like this would appear {_share(p)} of the time." if kind != "normal"
                 else f"Bell-shaped data would look this uneven {_share(p)} of the time.")]
        self.log(verdict)
        return pl.DataFrame(head + rows, schema=SCHEMA, orient="row")
