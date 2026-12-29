from typing import Any, Dict, List, Optional

import polars as pl

from app.tools.base import BaseNode, ConfigurationError
from app.utils.dtypes import is_numeric, wide
from app.utils.writers import HTML_COLUMN

# Fixed order, chosen so neighbours stay apart for colour-blind readers too.
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
OTHER = "#9aa3af"
SYMBOLS = ["circle", "diamond", "square", "triangle-up", "x", "star", "cross", "triangle-down"]
INK, MUTED, GRID = "#191919", "#666666", "#ececec"
MAX_POINTS = 20_000

TYPES = [("bar", "Bars"), ("barh", "Horizontal bars"), ("line", "Line"), ("area", "Area"), ("scatter", "Scatter"), ("histogram", "Histogram"),
         ("box", "Box plot"), ("violin", "Violin"), ("pie", "Donut"), ("heatmap", "Heat map"), ("treemap", "Treemap"), ("funnel", "Funnel"),
         ("waterfall", "Waterfall"), ("sankey", "Sankey (flows)"), ("scatter_3d", "3D scatter")]
GROUPED = ["bar", "barh", "line", "area", "scatter", "histogram", "box", "violin", "scatter_3d", "treemap"]
TOTALS = ["bar", "barh", "line", "area", "pie", "heatmap", "treemap", "funnel", "waterfall", "sankey"]
NEEDS_Y = {"scatter": "Y", "box": "Values", "violin": "Values", "scatter_3d": "Y", "heatmap": "Y", "sankey": "To"}


class VisualizationNode(BaseNode):
    MANIFEST = {
        "id": "visualization",
        "name": "Chart",
        "category": "reporting",
        "icon": "BarChart3",
        "description": "Draw an interactive chart. Hover for values, and save it as an image or a web page.",
        "ui_schema": [
            {"field": "chartType", "type": "chart_type", "label": "Chart", "options": [{"label": n, "value": v} for v, n in TYPES], "default": "bar"},
            {"field": "xAxis", "type": "column_select", "label": "X Axis or Category", "default": "", "required": True},
            {"field": "yAxis", "type": "column_select", "label": "Y Axis or Value", "default": "", "help": "Leave empty to count rows."},
            {"field": "zAxis", "type": "column_select", "label": "Colour Value or Z Axis", "default": "", "show_if": {"chartType": ["heatmap", "scatter_3d", "sankey"]}},
            {"field": "aggregation", "type": "select", "label": "Combine Rows With the Same Category", "default": "sum", "show_if": {"chartType": TOTALS},
             "options": [{"label": "Total", "value": "sum"}, {"label": "Average", "value": "mean"}, {"label": "Count rows", "value": "count"},
                         {"label": "Smallest", "value": "min"}, {"label": "Largest", "value": "max"}, {"label": "Don't combine", "value": "none"}]},
            {"field": "colorBy", "type": "column_select", "label": "Colour By", "default": "", "show_if": {"chartType": GROUPED}},
            {"field": "barmode", "type": "select", "label": "Groups", "default": "group", "show_if": {"chartType": ["bar", "barh", "histogram"]},
             "options": [{"label": "Side by side", "value": "group"}, {"label": "Stacked", "value": "stack"}]},
            {"field": "sortBy", "type": "select", "label": "Order", "default": "data", "show_if": {"chartType": ["bar", "barh", "pie", "funnel"]},
             "options": [{"label": "As in the data", "value": "data"}, {"label": "Largest first", "value": "desc"}, {"label": "Smallest first", "value": "asc"}]},
            {"field": "topN", "type": "number", "label": "Show Only the Top", "default": None, "min": 1, "placeholder": "All",
             "show_if": {"chartType": ["bar", "barh", "pie", "funnel", "treemap"]}},
            {"field": "trendline", "type": "boolean", "label": "Add a trend line", "default": False, "show_if": {"chartType": ["scatter"]}},
            {"field": "title", "type": "string", "label": "Title", "default": ""},
        ],
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        df = self.input_frame(inputs)
        kind = self.text("chartType", "bar")
        if kind not in dict(TYPES):
            raise ConfigurationError(f"Unknown chart type '{kind}'.")
        x, y, z = self.text("xAxis"), self.text("yAxis"), self.text("zAxis")
        color = self.text("colorBy") if kind in GROUPED else ""
        if not x:
            raise ConfigurationError("Choose a column for the X axis or category.")
        if kind in NEEDS_Y and not y:
            raise ConfigurationError(f"This chart also needs a column for '{NEEDS_Y[kind]}'.")
        if kind == "scatter_3d" and not z:
            raise ConfigurationError("A 3D scatter needs a column for the Z axis.")
        self.require_columns(df, [c for c in (x, y, z, color) if c])
        if not df.height:
            raise ConfigurationError("There are no rows to draw.")
        # Totals of small whole numbers must not wrap around, and charts don't know exact decimals.
        df = df.with_columns([pl.col(c).cast(pl.Float64) if isinstance(t, pl.Decimal) else wide(pl.col(c), t) for c, t in df.schema.items()])
        numeric = [c for c in ([y] if kind not in ("sankey", "heatmap") else []) + [z] if c]
        count = kind in TOTALS and self.text("aggregation", "sum") == "count"
        for col in numeric:
            if not is_numeric(df.schema[col]) and not count and not (kind in ("scatter", "scatter_3d") and df.schema[col].is_temporal()):
                raise ConfigurationError(f"'{col}' is {df.schema[col]}, but this chart needs a number there. Convert it with a Select tool, or count rows instead.")
        fig = self._build(kind, df, x, y, z, color)
        self._style(fig, kind, x, y, color)
        # The chart fills whatever it is shown in: the results panel, a browser tab or a saved page.
        html = "<style>body{margin:0}</style>" + fig.to_html(full_html=False, include_plotlyjs="cdn", default_height="max(100vh, 220px)", config={
            "responsive": True, "displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"],
            "toImageButtonOptions": {"format": "png", "filename": self.text("title") or "chart", "scale": 2}})
        return pl.DataFrame({HTML_COLUMN: [html]})

    # -- data

    def _total(self, df: pl.DataFrame, keys: List[str], value: str) -> tuple:
        """One row per category. Drawing raw rows would stack them on top of each other."""
        how = self.text("aggregation", "sum")
        if not value or how == "count":
            return df.group_by(keys, maintain_order=True).agg(pl.len().alias("Rows")), "Rows"
        if how == "none":
            return df.select(list(dict.fromkeys(keys + [value]))), value
        name = value if value not in keys else f"{value} "
        return df.group_by(keys, maintain_order=True).agg(getattr(pl.col(value), how)().alias(name)), name

    def _arrange(self, df: pl.DataFrame, x: str, value: str) -> pl.DataFrame:
        order = self.text("sortBy", "data")
        top = int(self.number("topN", 0) or 0)
        if order == "data" and not top:
            return df
        size = df.group_by(x, maintain_order=True).agg(pl.col(value).sum().alias("__size"))
        if top and size.height > top:
            keep = size.sort("__size", descending=True).head(top)
            self.log(f"Showing the top {top} of {size.height} categories.")
            size = size.join(keep.select(x), on=x, how="semi", nulls_equal=True, maintain_order="left")
        if order != "data":
            size = size.sort("__size", descending=order == "desc", maintain_order=True)
        return size.with_row_index("__order").join(df, on=x, how="left", nulls_equal=True).sort("__order", maintain_order=True).drop("__order", "__size")

    def _groups(self, df: pl.DataFrame, color: str) -> tuple:
        """At most 8 colours. Smaller groups are drawn together as Other."""
        labels = df[color].cast(pl.String).fill_null("(empty)")
        names = labels.unique(maintain_order=True).to_list()
        if len(names) > len(PALETTE):
            keep = labels.value_counts(sort=True)[color].head(len(PALETTE) - 1).to_list()
            self.log(f"'{color}' has {len(names)} values. The {len(keep)} most common have their own colour and the rest are 'Other'.")
            labels = pl.select(pl.when(labels.is_in(keep)).then(labels).otherwise(pl.lit("Other")).alias(color))[color]
            names = [n for n in names if n in keep] + ["Other"]
        colors = {n: OTHER if n == "Other" else PALETTE[i] for i, n in enumerate(names)}
        return df.with_columns(labels.alias(color)), names, colors

    # -- drawing

    def _build(self, kind: str, df: pl.DataFrame, x: str, y: str, z: str, color: str) -> Any:
        import plotly.graph_objects as go
        fig = go.Figure()
        if kind in ("scatter", "scatter_3d") and df.height > MAX_POINTS:
            self.log(f"Drawing {MAX_POINTS:,} random points out of {df.height:,}.")
            df = df.sample(MAX_POINTS, seed=0)

        if kind == "pie":
            data, value = self._total(df, [x], y)
            if data[value].min() is not None and data[value].min() < 0:
                raise ConfigurationError("A donut can't show negative values. Use bars.")
            data = self._arrange(data, x, value)
            if data.height > len(PALETTE):
                rest = data.sort(value, descending=True, maintain_order=True)
                head = rest.head(len(PALETTE) - 1)
                names = head[x].cast(pl.String).to_list() + ["Other"]
                values = head[value].to_list() + [rest.slice(head.height)[value].sum()]
            else:
                names, values = data[x].cast(pl.String).to_list(), data[value].to_list()
            colors = [OTHER if n == "Other" else PALETTE[i % 8] for i, n in enumerate(names)]
            return fig.add_pie(labels=names, values=values, hole=.55, sort=False, textinfo="label+percent", textposition="outside",
                               marker=dict(colors=colors, line=dict(color="white", width=2)), showlegend=False)
        if kind == "heatmap":
            how = self.text("aggregation", "sum")
            if z and how != "count":
                cells = df.group_by([y, x], maintain_order=True).agg(getattr(pl.col(z), how if how != "none" else "mean")().alias("v"))
            else:
                cells = df.group_by([y, x], maintain_order=True).agg(pl.len().alias("v"))
            grid = cells.with_columns(pl.col(x).cast(pl.String).fill_null("(empty)"), pl.col(y).cast(pl.String).fill_null("(empty)"))
            xs, ys = [self._labels(df[c]) for c in (x, y)]
            lookup = {(b, a): v for a, b, v in grid.select(y, x, "v").iter_rows()}
            matrix = [[lookup.get((b, a)) for b in xs] for a in ys]
            flat = [v for row in matrix for v in row if v is not None]
            diverging = bool(flat) and min(flat) < 0 < max(flat)
            scale = [[0, "#ec4647"], [.5, "#f1f1f1"], [1, "#257de0"]] if diverging else [[0, "#e8f1fd"], [1, "#0d4a94"]]
            return fig.add_heatmap(x=xs, y=ys, z=matrix, colorscale=scale, zmid=0 if diverging else None, xgap=2, ygap=2, hoverongaps=False,
                                   colorbar=dict(title=z or "Rows", outlinewidth=0), hovertemplate=f"{x}: %{{x}}<br>{y}: %{{y}}<br>%{{z:,.4~g}}<extra></extra>")
        if kind == "sankey":
            links, value = (df.group_by([x, y], maintain_order=True).agg(pl.col(z).sum().alias("v")), "v") if z else \
                (df.group_by([x, y], maintain_order=True).agg(pl.len().alias("v")), "v")
            links = links.drop_nulls([x, y])
            # The two sides are separate, so the same name on both does not make a loop.
            left, right = [links[c].cast(pl.String).unique(maintain_order=True).to_list() for c in (x, y)]
            return fig.add_sankey(node=dict(label=left + right, pad=18, thickness=16, line=dict(width=0),
                                            color=[PALETTE[i % 8] for i in range(len(left))] + [OTHER] * len(right)),
                                  link=dict(source=[left.index(v) for v in links[x].cast(pl.String)],
                                            target=[len(left) + right.index(v) for v in links[y].cast(pl.String)],
                                            value=links[value].to_list(), color="rgba(120,130,145,.28)"))
        if kind == "treemap":
            keys = [color, x] if color and color != x else [x]
            data, value = self._total(df, keys, y)
            data = self._arrange(data, x, value).filter(pl.col(value) > 0)
            ids, labels, parents, values, colors = [], [], [], [], []
            shade = {}
            if len(keys) == 2:
                for i, (name, total) in enumerate(data.group_by(color, maintain_order=True).agg(pl.col(value).sum()).iter_rows()):
                    shade[name] = PALETTE[i] if i < 8 else OTHER
                    ids.append(f"g/{name}"), labels.append(str(name)), parents.append(""), values.append(total), colors.append(shade[name])
            for i, row in enumerate(data.iter_rows(named=True)):
                group = row[color] if len(keys) == 2 else None
                ids.append(f"i/{group}/{row[x]}/{i}"), labels.append(str(row[x])), parents.append(f"g/{group}" if len(keys) == 2 else "")
                values.append(row[value]), colors.append(shade.get(group, PALETTE[0]))
            return fig.add_treemap(ids=ids, labels=labels, parents=parents, values=values, branchvalues="total" if len(keys) == 2 else "remainder",
                                   marker=dict(colors=colors, line=dict(color="white", width=2)), textinfo="label+value")
        if kind == "funnel":
            data, value = self._total(df, [x], y)
            data = self._arrange(data, x, value)
            return fig.add_funnel(y=data[x].cast(pl.String).to_list(), x=data[value].to_list(), marker_color=PALETTE[0], textinfo="value+percent initial")
        if kind == "waterfall":
            data, value = self._total(df, [x], y)
            names = data[x].cast(pl.String).to_list()
            return fig.add_waterfall(x=names + ["Total"], y=data[value].to_list() + [0], measure=["relative"] * len(names) + ["total"],
                                     increasing_marker_color=PALETTE[0], decreasing_marker_color=PALETTE[1], totals_marker_color="#6b7280",
                                     connector_line=dict(color="#c4c9d1", width=1))

        value = y
        if kind in ("bar", "barh", "line", "area"):
            same = color == x
            keys = [x] if same or not color else [x, color]
            if color and not same:
                df, names, colors = self._groups(df, color)
            data, value = self._total(df, keys, y)
            data = self._arrange(data, x, value) if kind in ("bar", "barh") else data.sort(x, nulls_last=True, maintain_order=True)
            if kind in ("line", "area") and self.text("aggregation", "sum") == "none":
                data = df.select(list(dict.fromkeys(keys + [y]))).sort(x, nulls_last=True, maintain_order=True)
        else:
            same, data = False, df
            if color:
                data, names, colors = self._groups(df, color)
        self._value = value
        parts = [(None, data, PALETTE[0], 0)] if not color or same else \
            [(n, data.filter(pl.col(color) == n), colors[n], i) for i, n in enumerate(names)]
        for name, part, shade, i in parts:
            common = dict(name=name, showlegend=name is not None)
            xs = part[x].to_list() if is_numeric(part.schema[x]) or part.schema[x].is_temporal() else part[x].cast(pl.String).fill_null("(empty)").to_list()
            if kind == "histogram":
                fig.add_histogram(x=xs, marker=dict(color=shade, line=dict(color="white", width=1)), opacity=1, **common)
                continue
            ys = part[value].to_list()
            if kind in ("bar", "barh"):
                flat = kind == "barh"
                fig.add_bar(x=ys if flat else xs, y=xs if flat else ys, orientation="h" if flat else "v",
                            marker=dict(color=shade, line=dict(color="white", width=1)), **common)
            elif kind in ("line", "area"):
                fig.add_scatter(x=xs, y=ys, mode="lines+markers" if len(xs) <= 60 and kind == "line" else "lines", line=dict(color=shade, width=2),
                                marker=dict(size=8, line=dict(color="white", width=2)), connectgaps=False,
                                **(dict(stackgroup="a") if kind == "area" and name else dict(fill="tozeroy", fillcolor="rgba(37,125,224,.15)") if kind == "area" else {}), **common)
            elif kind == "scatter":
                fig.add_trace((go.Scattergl if len(xs) > 2000 else go.Scatter)(
                    x=xs, y=ys, mode="markers", marker=dict(color=shade, size=8, opacity=.8, symbol=SYMBOLS[i % 8], line=dict(color="white", width=1)), **common))
            elif kind == "scatter_3d":
                fig.add_scatter3d(x=xs, y=ys, z=part[z].to_list(), mode="markers", marker=dict(color=shade, size=4, opacity=.8), **common)
            elif kind == "box":
                fig.add_box(x=xs, y=ys, marker_color=shade, line_width=2, boxpoints="outliers", **common)
            elif kind == "violin":
                fig.add_violin(x=xs, y=ys, line_color=shade, box_visible=True, meanline_visible=True, points=False, **common)
        if kind == "scatter" and self.flag("trendline"):
            self._trend(fig, data, x, y)
        return fig

    @staticmethod
    def _labels(series: pl.Series) -> List[str]:
        ordered = series.unique(maintain_order=True)
        if is_numeric(series.dtype) or series.dtype.is_temporal():
            ordered = ordered.sort(nulls_last=True)
        return ordered.cast(pl.String).fill_null("(empty)").to_list()

    def _trend(self, fig: Any, df: pl.DataFrame, x: str, y: str) -> None:
        import numpy as np
        if not is_numeric(df.schema[x]) or not is_numeric(df.schema[y]):
            self.log("A trend line needs numbers on both axes.")
            return
        clean = df.select(pl.col(x).cast(pl.Float64).alias("x"), pl.col(y).cast(pl.Float64).alias("y")).drop_nulls().drop_nans()
        if clean["x"].n_unique() < 2:
            return
        slope, start = np.polyfit(clean["x"].to_numpy(), clean["y"].to_numpy(), 1)
        r = float(np.corrcoef(clean["x"].to_numpy(), clean["y"].to_numpy())[0, 1]) if clean["y"].n_unique() > 1 else 0.0
        ends = [clean["x"].min(), clean["x"].max()]
        fig.add_scatter(x=ends, y=[slope * e + start for e in ends], mode="lines", line=dict(color=INK, width=2, dash="dash"), name=f"Trend, R² = {r * r:.3f}", showlegend=True)
        self.log(f"Trend: {y} = {slope:.6g} × {x} + {start:.6g}, R² = {r * r:.4f}")

    def _style(self, fig: Any, kind: str, x: str, y: str, color: str) -> None:
        title = self.text("title")
        fig.update_layout(
            template="plotly_white", margin=dict(l=64, r=28, t=52 if title else 24, b=48), paper_bgcolor="white", plot_bgcolor="white",
            font=dict(family="Inter, system-ui, sans-serif", size=13, color=MUTED), hoverlabel=dict(bgcolor="white", bordercolor="#d4d8de", font=dict(size=13, color=INK)),
            legend=dict(title=dict(text=color or None), font=dict(color=INK)), barmode="stack" if self.text("barmode") in ("stack", "relative") else "group", bargap=.25)
        if title:
            fig.update_layout(title=dict(text=title, x=0, xref="paper", font=dict(size=18, color=INK)))
        if kind in ("pie", "treemap", "sankey"):
            return
        value = getattr(self, "_value", y) or y
        if kind == "scatter_3d":
            fig.update_layout(scene=dict(xaxis_title=x, yaxis_title=y, zaxis_title=self.text("zAxis")))
            return
        flat = kind == "barh"
        x_title, y_title = (value, x) if flat else (x, "Rows" if kind == "histogram" else value)
        if kind == "funnel":
            x_title, y_title = "", x
        fig.update_xaxes(title=x_title, showgrid=flat, gridcolor=GRID, zeroline=False, linecolor="#c4c9d1", automargin=True)
        fig.update_yaxes(title=y_title, showgrid=not flat and kind != "heatmap", gridcolor=GRID, zeroline=not flat and kind != "heatmap", zerolinecolor="#c4c9d1", automargin=True)
        if flat or kind == "heatmap":
            fig.update_yaxes(autorange="reversed")
        if kind in ("bar", "barh", "histogram"):
            fig.update_layout(barcornerradius=4)
        for col, axis in ((x, fig.update_xaxes if not flat else fig.update_yaxes), (y, fig.update_yaxes if not flat else fig.update_xaxes)):
            if col and value == col or col == x:
                fmt = self._format(self.upstream_semantic_metadata.get(col))
                if fmt and not (col == y and self.text("aggregation") == "count"):
                    axis(**fmt)

    @staticmethod
    def _format(semantic: Optional[str]) -> Optional[Dict[str, str]]:
        if semantic == "percentage":
            return dict(tickformat=".0%")
        symbol = {"currency_usd": "$", "currency_eur": "€", "currency_gbp": "£", "currency_jpy": "¥", "currency_inr": "₹"}.get(semantic or "")
        return dict(tickprefix=symbol, tickformat=",") if symbol else None
