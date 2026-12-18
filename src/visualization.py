"""Bounded, reusable Plotly charts for transaction-level EDA tables."""

from html import escape
from textwrap import wrap

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st

from src.analysis import select_products, select_rules, display_itemset
from src.insights import BUNDLE, CROSS, rank_recommendations


MAX_CHART_PRODUCTS = 50
MAX_BASKET_BINS = 50
BLUE = "#2563EB"
TEAL = "#0F766E"
VIOLET = "#7C3AED"
AMBER = "#F59E0B"
EMERALD = "#10B981"
ROSE = "#E11D48"
CYAN = "#0891B2"
INDIGO = "#4F46E5"
MINT = "#5EEAD4"
CHART_COLORS = [TEAL, BLUE, VIOLET, AMBER, EMERALD, ROSE, CYAN, INDIGO]
DARK_CHART_COLORS = ["#2DD4BF", "#60A5FA", "#A78BFA", "#FBBF24", "#34D399", "#FB7185", "#22D3EE", "#818CF8"]

# Keep hover details, legends and image export without changing the analysis view.
PLOTLY_CONFIG = {
    "scrollZoom": False,
    "doubleClick": False,
    "displaylogo": False,
    "modeBarButtonsToRemove": ["zoom2d", "pan2d", "select2d", "lasso2d",
                               "zoomIn2d", "zoomOut2d", "autoScale2d", "resetScale2d"],
}


def _chart_colors(count, *, reverse=False):
    palette = DARK_CHART_COLORS if st.session_state.get("basketiq_theme") == "dark" else CHART_COLORS
    if reverse:
        palette = palette[::-1]
    return [palette[index % len(palette)] for index in range(count)]


def _accent(light, dark):
    return dark if st.session_state.get("basketiq_theme") == "dark" else light


def _chart_height(count=0, *, row_height=34, minimum=360, maximum=900):
    """Give categorical charts room per label while bounding rendering cost."""
    return max(minimum, min(maximum, 210 + row_height * max(0, int(count))))


def _tick_labels(values, limit=21):
    """Bound label width on narrow charts. Hover still identifies the full category."""
    # Keep distinguishing suffixes such as a second product or a model number.
    tail = limit // 2
    return [
        escape(name if len(name) <= limit else name[:limit - tail - 1] + "…" + name[-tail:])
        for name in values
    ]


def _count_axis(values):
    """Keep small basket counts on distinct whole-number ticks."""
    return {"tickformat": ",d", "dtick": 1 if max(values, default=0) <= 10 else None}


def opportunity_chart(rows, category, top_n=5):
    """Compare whole bundles by basket count or directed suggestions by lift."""
    if category not in (CROSS, BUNDLE):
        raise ValueError("Choose Cross-selling or Bundles.")
    bundles = category == BUNDLE
    chosen = rank_recommendations(rows, category=category, top_n=min(top_n, 10),
                                  sort_by="support" if bundles else "lift")
    figure = go.Figure()
    title = "Baskets per bundle" if bundles else "Cross-selling lift"
    if chosen:
        labels, details = [], []
        for i, row in enumerate(chosen, 1):
            left, right = (" + ".join(side) for side in (row.antecedents, row.consequents))
            name = " + ".join(row.products) if bundles else f"{left} → {right}"
            lines = wrap(f"{i}. {name}", width=21, max_lines=3, placeholder="…")
            labels.append("<br>".join(escape(line) for line in lines))
            details.append(f"{escape(name)}<br>{row.occurrence_count:,} baskets · "
                           f"{row.support:.2%} support<br>{row.confidence:.2%} confidence · {row.lift:.3f} lift")
        figure.add_bar(
            x=[r.occurrence_count if bundles else r.lift for r in chosen],
            y=labels, orientation="h", marker_color=BLUE if bundles else TEAL,
            customdata=details, hovertemplate="%{customdata}<extra></extra>",
            texttemplate="%{x:,.0f}" if bundles else "%{x:.2f}×", textposition="auto",
        )
        figure.update_yaxes(autorange="reversed", automargin=True, type="category")
        figure.update_xaxes(rangemode="tozero", title="Observed baskets" if bundles else "Lift",
                            nticks=4, **(_count_axis([r.occurrence_count for r in chosen]) if bundles else {"tickformat": ".2f"}))
    return _mining_style(figure, title, _chart_height(len(chosen), row_height=58, minimum=260, maximum=900))


def _style(figure: go.Figure, title: str, *, height: int = 400, empty_text="No transaction data available") -> go.Figure:
    dark = st.session_state.get("basketiq_theme") == "dark"
    bg = "#1E293B" if dark else "#FFFFFF"
    text = "#F8FAFC" if dark else "#0F172A"
    muted = "#CBD5E1" if dark else "#475569"
    grid = "#334155" if dark else "#E2E8F0"
    border = "#475569" if dark else "#CBD5E1"
    figure.update_layout(
        title=dict(text=title, x=.025, xanchor="left", xref="container", y=.975, yanchor="top",
                   font=dict(size=15, color=text, weight=600)),
        template="plotly_dark" if dark else "plotly_white", height=height,
        margin=dict(l=18, r=42, t=54, b=48), font=dict(size=12, family="Inter, Segoe UI, Arial, sans-serif", color=text),
        colorway=_chart_colors(len(CHART_COLORS)), paper_bgcolor=bg, plot_bgcolor=bg,
        dragmode=False, showlegend=False, bargap=.24, barcornerradius=4,
        hoverlabel=dict(namelength=-1, bgcolor="#263449" if dark else "#FFFFFF", bordercolor=border, font=dict(color=text, size=12)),
    )
    figure.update_xaxes(fixedrange=True, gridcolor=grid, griddash="dot", zerolinecolor=border, linecolor=border, tickfont=dict(color=muted), title_font=dict(color=muted))
    figure.update_yaxes(fixedrange=True, gridcolor=grid, zerolinecolor=border, linecolor=border, tickfont=dict(color=muted), title_font=dict(color=muted))
    if not figure.data:
        figure.add_annotation(text=empty_text, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)
    return figure


def product_frequency_chart(statistics: pd.DataFrame, top_n: int = 10, *, least: bool = False) -> go.Figure:
    """Largest/least frequencies first, with full product labels in tooltips."""
    selected = select_products(statistics, top_n, least=least).head(MAX_CHART_PRODUCTS) if not statistics.empty else statistics
    figure = go.Figure()
    if not selected.empty:
        products = selected["product"].astype(str).tolist()
        counts = selected["transaction_count"].astype(int).tolist()
        figure.add_bar(
            x=counts, y=products, orientation="h", width=.72,
            marker_color=_chart_colors(len(selected), reverse=least),
            marker_line_color=_accent("#FFFFFF", "#1E293B"), marker_line_width=.7,
            customdata=selected[["penetration_pct"]].to_numpy(),
            text=counts, texttemplate="%{x:,.0f}", textposition="outside", cliponaxis=False,
            textfont=dict(size=11, color=_accent("#334155", "#E2E8F0")),
            hovertemplate="%{y}<br>Transactions: %{x:,.0f}<br>Penetration: %{customdata[0]:.2f}%<extra></extra>",
        )
    figure.update_xaxes(title="Transactions containing product", rangemode="tozero",
                        **_count_axis(selected["transaction_count"].tolist() if not selected.empty else []))
    figure.update_yaxes(title="Product", type="category", categoryorder="array",
                        categoryarray=selected["product"].astype(str).tolist() if not selected.empty else [],
                        autorange="reversed", automargin=True, tickfont=dict(size=11))
    if not selected.empty:
        maximum = max(counts, default=1)
        figure.update_xaxes(range=[0, maximum * 1.22], title="Baskets containing product")
        figure.update_yaxes(tickvals=products, ticktext=_tick_labels(products))
    return _style(figure, "Least frequently purchased products" if least else "Most frequently purchased products",
                  height=_chart_height(len(selected), row_height=34))


def product_penetration_chart(statistics: pd.DataFrame, top_n: int = 10) -> go.Figure:
    selected = select_products(statistics, top_n).head(MAX_CHART_PRODUCTS) if not statistics.empty else statistics
    figure = go.Figure()
    if not selected.empty:
        products = selected["product"].astype(str).tolist()
        percentages = selected["penetration_pct"].astype(float).tolist()
        figure.add_bar(
            x=percentages, y=products, orientation="h", width=.72,
            marker_color=_chart_colors(len(selected)),
            marker_line_color=_accent("#FFFFFF", "#1E293B"), marker_line_width=.7,
            customdata=selected[["transaction_count"]].to_numpy(),
            text=percentages, texttemplate="%{x:.1f}%", textposition="outside", cliponaxis=False,
            textfont=dict(size=11, color=_accent("#334155", "#E2E8F0")),
            hovertemplate="%{y}<br>Penetration: %{x:.2f}%<br>Transactions: %{customdata[0]:,.0f}<extra></extra>",
        )
    figure.update_xaxes(title="Share of baskets containing product", range=[0, 100], ticksuffix="%", tickformat=".0f")
    figure.update_yaxes(title="Product", type="category", categoryorder="array",
                        categoryarray=selected["product"].astype(str).tolist() if not selected.empty else [],
                        autorange="reversed", automargin=True, tickfont=dict(size=11))
    if not selected.empty:
        figure.update_yaxes(tickvals=products, ticktext=_tick_labels(products))
    return _style(figure, "Product penetration", height=_chart_height(len(selected), row_height=34))


def basket_distribution_chart(distribution: pd.DataFrame) -> go.Figure:
    """Keep every basket: contiguous size bands bound large chart cardinality."""
    data = distribution.sort_values("basket_size").copy() if not distribution.empty else distribution.copy()
    figure = go.Figure()
    binned = len(data) > MAX_BASKET_BINS
    if not data.empty:
        if binned:
            # Equal-width integer bands preserve totals and show full size ranges.
            width = max(1, (int(data["basket_size"].max()) - int(data["basket_size"].min()) + MAX_BASKET_BINS) // MAX_BASKET_BINS)
            minimum = int(data["basket_size"].min())
            data["lower"] = ((data["basket_size"] - minimum) // width) * width + minimum
            data = data.groupby("lower", as_index=False)[["transaction_count", "percentage"]].sum()
            labels = [f"{lower}–{lower + width - 1}" for lower in data["lower"]]
        else:
            labels = data["basket_size"].astype(str).tolist()
        show_values = len(labels) <= 18
        figure.add_bar(
            x=labels, y=data["transaction_count"].tolist(), marker_color=_chart_colors(len(labels)),
            width=.72,
            marker_line_color=_accent("#FFFFFF", "#1E293B"), marker_line_width=.7,
            customdata=data[["percentage"]].to_numpy(),
            text=data["transaction_count"].tolist() if show_values else None,
            texttemplate="%{y:,.0f}" if show_values else None,
            textposition="outside" if show_values else None,
            cliponaxis=False,
            hovertemplate="Basket size: %{x}<br>Transactions: %{y:,.0f}<br>Share: %{customdata[0]:.2f}%<extra></extra>",
        )
    figure.update_xaxes(title="Unique products per basket (size bands)" if binned else "Unique products per basket",
                        type="category", categoryorder="array", categoryarray=labels if not data.empty else [],
                        tickangle=-35 if len(data) > 12 else 0, automargin=True)
    figure.update_yaxes(title="Transactions", rangemode="tozero",
                        **_count_axis(data["transaction_count"].tolist() if not data.empty else []))
    height = max(390, min(570, 370 + len(data) * 3))
    return _style(figure, "Basket size distribution" + (" — grouped size bands" if binned else ""), height=height)


def basket_type_chart(types: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    if not types.empty and types["transaction_count"].sum() > 0:
        figure.add_pie(
            labels=types["basket_type"].tolist(), values=types["transaction_count"].tolist(),
            hole=0.62, sort=False, marker=dict(colors=[_accent(TEAL, "#2DD4BF"), _accent(CYAN, "#22D3EE")], line=dict(color=_accent("#FFFFFF", "#1E293B"), width=3)), textinfo="label+percent",
            texttemplate="%{label}<br>%{percent:.1%}",
            textfont=dict(size=12),
            hovertemplate="%{label}<br>Transactions: %{value:,.0f}<br>Share: %{percent:.2%}<extra></extra>",
        )
    return _style(figure, "Single vs. multi-product baskets")


def _mining_style(figure, title, height=400):
    return _style(figure, title, height=height, empty_text="No matching analysis results")


def _finite_rows(data, columns):
    if data.empty:
        return data.copy()
    return data.loc[np.isfinite(data[columns]).all(axis=1)].copy()


def _horizontal_results(data, value, label, title, *, percentage=False, color=TEAL):
    figure = go.Figure()
    if not data.empty:
        values = (data[value] * (100 if percentage else 1)).astype(float).tolist()
        labels = data[label].astype(str).tolist()
        texttemplate = "%{x:.1f}%" if percentage else ("%{x:.2f}×" if value == "lift" else "%{x:,.0f}")
        figure.add_bar(
            x=values, y=labels, orientation="h", width=.70,
            marker_color=_accent(color, {TEAL: "#2DD4BF", BLUE: "#60A5FA", VIOLET: "#A78BFA", AMBER: "#FBBF24", EMERALD: "#34D399", CYAN: "#22D3EE"}.get(color, color)),
            marker_line_color=_accent("#FFFFFF", "#1E293B"), marker_line_width=.7,
            text=values, texttemplate=texttemplate, textposition="outside", cliponaxis=False,
            textfont=dict(size=11, color=_accent("#334155", "#E2E8F0")),
            hovertemplate="%{y}<br>" + value.title() + ": %{x:.2f}" + ("%" if percentage else "") + "<extra></extra>",
        )
        # Keep both sides visible when a long rule would otherwise fill the plot.
        separator, limit = ("<br>→ ", 19) if len(labels) <= 20 else (" → ", 9)
        ticks = [separator.join(_tick_labels(name.split(" → ", 1), limit)) for name in labels]
        figure.update_yaxes(tickvals=labels, ticktext=ticks)
        if percentage:
            ceiling = min(100, max(values) * 1.18) or 1
            figure.update_xaxes(range=[0, ceiling], tickformat=".1f" if ceiling < 10 else ".0f", nticks=5)
        elif values:
            figure.update_xaxes(range=[0, max(values) * 1.22 if max(values) else 1])
    figure.update_xaxes(title=value.replace("_", " ").title() + (" (%)" if percentage else ""),
                        rangemode="tozero", ticksuffix="%" if percentage else "")
    figure.update_yaxes(type="category", categoryorder="array", categoryarray=data[label].astype(str).tolist() if not data.empty else [],
                        autorange="reversed", automargin=True, tickfont=dict(size=11))
    return _mining_style(figure, title, _chart_height(len(data), row_height=42 if label == "rule_label" else 34))


def frequent_itemsets_chart(itemsets, top_n=10):
    selected = _finite_rows(itemsets, ["support"])
    if not selected.empty:
        selected = selected.sort_values(["support", "length", "itemset_label"], ascending=[False, True, True]).head(min(50, top_n))
        selected["itemset_label"] = selected["itemsets"].map(display_itemset)
    return _horizontal_results(selected, "support", "itemset_label", "Top frequent itemsets by support", percentage=True, color=TEAL)


def itemset_length_chart(itemsets):
    figure = go.Figure()
    if not itemsets.empty:
        distribution = itemsets.groupby("length").size().sort_index()
        figure.add_bar(x=distribution.index.tolist(), y=distribution.tolist(), marker_color=_accent(BLUE, "#60A5FA"),
                       text=distribution.tolist(), texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False,
                       hovertemplate="Length: %{x}<br>Itemsets: %{y:,.0f}<extra></extra>")
    figure.update_xaxes(title="Products per itemset", dtick=1)
    figure.update_yaxes(title="Frequent itemsets", rangemode="tozero",
                        **_count_axis(list(figure.data[0].y) if figure.data else []))
    return _mining_style(figure, "Frequent itemset length distribution")


def rule_ranking_chart(rules, top_n=10, *, metric="lift"):
    if metric not in {"lift", "confidence"}:
        raise ValueError("Rule chart metric must be lift or confidence.")
    selected = _finite_rows(rules, [metric])
    if not selected.empty:
        selected = select_rules(selected, sort_by=metric, top_n=min(top_n, 50))
        selected["rule_label"] = selected.apply(
            lambda row: f"{display_itemset(row['antecedents'])} → {display_itemset(row['consequents'])}", axis=1
        )
    color = VIOLET if metric == "lift" else AMBER
    return _horizontal_results(selected, metric, "rule_label", f"Top association rules by {metric}", percentage=metric == "confidence", color=color)


def rule_scatter_chart(rules, top_n=500):
    selected = _finite_rows(rules, ["support", "confidence", "lift"])
    if not selected.empty:
        selected = select_rules(selected, top_n=min(500, top_n))
        selected["rule_label"] = selected.apply(
            lambda row: f"{display_itemset(row['antecedents'])} → {display_itemset(row['consequents'])}", axis=1
        )
    figure = go.Figure()
    if not selected.empty:
        figure.add_scatter(
            x=(selected["support"] * 100).tolist(), y=(selected["confidence"] * 100).tolist(), mode="markers",
            text=selected["rule_label"].tolist(),
            marker=dict(size=12, opacity=.88, color=selected["lift"].tolist(), colorscale=[[0, "#93C5FD" if st.session_state.get("basketiq_theme") == "dark" else "#DBEAFE"], [.5, "#A78BFA" if st.session_state.get("basketiq_theme") == "dark" else "#7C3AED"], [1, "#2DD4BF" if st.session_state.get("basketiq_theme") == "dark" else "#0F766E"]], showscale=True, line=dict(color="#1E293B" if st.session_state.get("basketiq_theme") == "dark" else "#fff",width=1), colorbar=dict(title="Lift", tickfont=dict(color="#CBD5E1" if st.session_state.get("basketiq_theme") == "dark" else "#475569"))),
            customdata=selected[["lift"]].to_numpy(),
            hovertemplate="%{text}<br>Support: %{x:.2f}%<br>Confidence: %{y:.2f}%<br>Lift: %{customdata[0]:.3f}<extra></extra>",
        )
    figure.update_xaxes(title="Rule support (%)", rangemode="tozero", ticksuffix="%")
    figure.update_yaxes(title="Confidence (%)", range=[0, 100], ticksuffix="%")
    return _mining_style(figure, "Support vs. confidence")


def association_network_chart(rules, top_n=15, max_nodes=20):
    """Directed whole-itemset nodes; never infer individual edges from a bundle.

    Sorted nodes have a deterministic circular layout. Only complete rules whose
    two nodes fit the display budget are drawn. Limits affect the chart only.
    """
    if type(top_n) is not int or top_n < 1 or type(max_nodes) is not int or not 2 <= max_nodes <= 30:
        raise ValueError("Network limits require positive Top N and 2–30 nodes.")
    candidates = _finite_rows(rules, ["support", "confidence", "lift"])
    if not candidates.empty:
        candidates = select_rules(candidates, top_n=None)
    chosen = []
    nodes = set()
    for _, rule in candidates.iterrows():
        pair = {rule["antecedents"], rule["consequents"]}
        if len(nodes | pair) > max_nodes:
            continue
        chosen.append(rule)
        nodes |= pair
        if len(chosen) >= min(25, top_n):
            break
    figure = go.Figure()
    ordered = sorted(nodes, key=lambda items: tuple(sorted(items)))
    positions = {node: (float(np.cos(2*np.pi*i/len(ordered))), float(np.sin(2*np.pi*i/len(ordered)))) for i, node in enumerate(ordered)}
    for rule in chosen:
        start, end = positions[rule["antecedents"]], positions[rule["consequents"]]
        label = f"{display_itemset(rule['antecedents'])} → {display_itemset(rule['consequents'])}"
        hover = f'{label}<br>Support: {rule["support"]:.2%}<br>Confidence: {rule["confidence"]:.2%}<br>Lift: {rule["lift"]:.3f}'
        figure.add_scatter(x=[start[0], end[0]], y=[start[1], end[1]], mode="lines", line=dict(color="#64748B", width=1.5), text=[hover, hover], hovertemplate="%{text}<extra></extra>")
        # Stop the arrow just before the consequent node, with coordinates in data units.
        figure.add_annotation(x=.9*end[0]+.1*start[0], y=.9*end[1]+.1*start[1], ax=.65*end[0]+.35*start[0], ay=.65*end[1]+.35*start[1], xref="x", yref="y", axref="x", ayref="y", showarrow=True, arrowhead=3, arrowwidth=2, arrowcolor=TEAL, text="", hovertext=hover)
    if ordered:
        labels = [display_itemset(node) for node in ordered]
        captions = ["<br>".join(escape(line) for line in wrap(label, width=11, max_lines=2, placeholder="…"))
                    for label in labels]
        figure.add_scatter(
            x=[positions[node][0] for node in ordered], y=[positions[node][1] for node in ordered], mode="markers+text",
            text=captions, textfont=dict(size=11),
            textposition=[
                ("middle right" if x > .35 else "middle left" if x < -.35
                 else "bottom center" if y < 0 else "top center")
                for x, y in (positions[node] for node in ordered)
            ],
            customdata=labels, hovertemplate="Itemset: %{customdata}<extra></extra>",
            marker=dict(size=20, color=_accent(TEAL, "#2DD4BF"), line=dict(color=_accent("#FFFFFF", "#1E293B"), width=2)),
        )
    figure.update_xaxes(visible=False, range=[-1.9, 1.9])
    figure.update_yaxes(visible=False, range=[-1.5, 1.5], scaleanchor="x", scaleratio=1)
    return _mining_style(figure, f"Rule network · {len(chosen)} of {len(rules)} shown", 550)
