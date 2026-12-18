"""Verify figure semantics, limits, percentages, and dynamic labels."""

import pandas as pd
import plotly.graph_objects as go
import pytest

from src.analysis import analyze_dataset
from src.visualization import (
    basket_distribution_chart, basket_type_chart,
    product_frequency_chart, product_penetration_chart,
)


@pytest.fixture
def mining():
    from src.analysis import run_association_analysis
    matrix = pd.DataFrame({"Cable": [1,1,1,0,0], "Mouse": [1,1,0,1,0], "Stand": [1,0,0,0,1]}, dtype=bool)
    return run_association_analysis(matrix,.2,0,0,3)


@pytest.fixture
def eda():
    return analyze_dataset(pd.DataFrame({"transaction_id": ["1", "1", "2", "3"], "product": ["Tea", "Soup", "Tea", "Cake"]}))


def test_frequency_and_least_figures(eda):
    most = product_frequency_chart(eda.product_statistics, 2)
    least = product_frequency_chart(eda.product_statistics, 2, least=True)
    assert isinstance(most, go.Figure) and most.data[0].type == "bar"
    assert most.data[0].orientation == "h"
    assert list(most.data[0].y) == ["Tea", "Cake"]
    assert list(most.data[0].x) == [2, 1]
    assert list(least.data[0].y) == ["Cake", "Soup"]
    assert list(least.data[0].x) == [1, 1]
    assert most.layout.yaxis.autorange == "reversed" and most.layout.xaxis.rangemode == "tozero"
    assert most.layout.yaxis.type == "category"
    assert most.data[0].width == .72 and most.data[0].textposition == "outside"
    assert most.layout.xaxis.dtick == least.layout.xaxis.dtick == 1


def test_penetration_values_and_formatting(eda):
    figure = product_penetration_chart(eda.product_statistics, 2)
    assert list(figure.data[0].y) == ["Tea", "Cake"]
    assert list(figure.data[0].x) == pytest.approx([200 / 3, 100 / 3])
    assert figure.layout.xaxis.range == (0, 100) and figure.layout.xaxis.ticksuffix == "%"
    assert ".2f" in figure.data[0].hovertemplate and "%" in figure.data[0].hovertemplate
    assert figure.layout.yaxis.type == "category"


def test_date_shaped_product_labels_remain_categorical_and_heights_adapt():
    from src.visualization import product_frequency_chart
    small = pd.DataFrame({"product": ["2024-01-01", "2024-01-02"],
                          "transaction_count": [4, 2], "penetration_pct": [40.0, 20.0], "rank": [1, 2]})
    large = pd.DataFrame({"product": [f"Item {index}" for index in range(18)],
                          "transaction_count": list(range(18, 0, -1)),
                          "penetration_pct": [float(index) for index in range(18)],
                          "rank": list(range(1, 19))})
    small_chart = product_frequency_chart(small)
    large_chart = product_frequency_chart(large, 18)
    assert small_chart.layout.yaxis.type == large_chart.layout.yaxis.type == "category"
    assert list(small_chart.data[0].y) == ["2024-01-01", "2024-01-02"]
    assert large_chart.layout.height > small_chart.layout.height
    assert large_chart.layout.height <= 900
    assert large_chart.data[0].texttemplate == "%{x:,.0f}"


def test_basket_distribution_figure(eda):
    figure = basket_distribution_chart(eda.basket_distribution)
    assert figure.data[0].type == "bar" and figure.data[0].orientation is None
    assert list(figure.data[0].x) == ["1", "2"]
    assert list(figure.data[0].y) == [2, 1]
    assert ".2f" in figure.data[0].hovertemplate
    assert figure.layout.yaxis.dtick == 1


def test_donut_labels_values_and_percentages(eda):
    figure = basket_type_chart(eda.basket_types)
    assert figure.data[0].type == "pie" and figure.data[0].hole == 0.62
    assert list(figure.data[0].labels) == ["Single-product", "Multi-product"]
    assert list(figure.data[0].values) == [2, 1]
    assert "%{percent:.2%}" in figure.data[0].hovertemplate


@pytest.mark.parametrize("kind", ["most", "least", "penetration", "distribution", "donut"])
def test_empty_figures(kind):
    empty = pd.DataFrame()
    figure = {
        "most": lambda: product_frequency_chart(empty),
        "least": lambda: product_frequency_chart(empty, least=True),
        "penetration": lambda: product_penetration_chart(empty),
        "distribution": lambda: basket_distribution_chart(empty),
        "donut": lambda: basket_type_chart(empty),
    }[kind]()
    assert isinstance(figure, go.Figure) and not figure.data
    assert "No transaction data" in figure.layout.annotations[0].text


def test_single_product_and_dataset_replacement(eda):
    second = analyze_dataset(pd.DataFrame({"transaction_id": ["X"], "product": ["Jacket"]}))
    first_figure = product_frequency_chart(eda.product_statistics)
    second_figure = product_frequency_chart(second.product_statistics, 50)
    assert list(second_figure.data[0].y) == ["Jacket"]
    assert list(second_figure.data[0].x) == [1]
    assert "Jacket" not in first_figure.data[0].y
    assert list(product_penetration_chart(second.product_statistics).data[0].x) == [100]
    assert list(basket_type_chart(second.basket_types).data[0].values) == [1, 0]


def test_chart_product_limits_and_full_long_label_hover():
    long_name = ("A very long product description " * 8).strip()
    names = [long_name, *[f"Product {index:03}" for index in range(100)]]
    result = analyze_dataset(pd.DataFrame({"transaction_id": ["X"] * len(names), "product": names}))
    for figure in (product_frequency_chart(result.product_statistics, 200), product_penetration_chart(result.product_statistics, 200)):
        assert len(figure.data[0].y) == 50 and figure.layout.height <= 900
        assert long_name in figure.data[0].y
        assert max(map(len, figure.layout.yaxis.ticktext)) <= 50
    assert len(product_frequency_chart(result.product_statistics, 3).data[0].y) == 3


def test_long_rule_labels_keep_direction_and_do_not_change_values(mining):
    from src.visualization import rule_ranking_chart

    rules = mining.rules.head(1).copy()
    rules["antecedents"] = [frozenset(["Extra long technical product description"])]
    rules["consequents"] = [frozenset(["Accessory"])]
    rules["confidence"] = .035
    chart = rule_ranking_chart(rules, metric="confidence")
    assert "…" in chart.layout.yaxis.ticktext[0]
    assert chart.layout.yaxis.ticktext[0].endswith("scription<br>→ Accessory")
    assert "technical product description" in chart.data[0].y[0]
    assert chart.data[0].x[0] == pytest.approx(3.5)
    assert 3.5 < chart.layout.xaxis.range[1] < 5
    assert chart.layout.xaxis.fixedrange and chart.layout.yaxis.fixedrange


def test_basket_bands_are_bounded_without_dropping_transactions():
    distribution = pd.DataFrame({"basket_size": range(1, 202), "transaction_count": [2] * 201, "percentage": [100 / 201] * 201})
    saved = distribution.copy(deep=True)
    figure = basket_distribution_chart(distribution)
    assert len(figure.data[0].x) <= 50
    assert sum(figure.data[0].y) == 402
    assert "size bands" in figure.layout.title.text
    assert figure.data[0].customdata[:, 0].sum() == pytest.approx(100)
    pd.testing.assert_frame_equal(distribution, saved)


def test_figures_serialize_without_mutating_statistics(eda):
    saved = eda.product_statistics.copy(deep=True)
    for figure in (product_frequency_chart(eda.product_statistics), product_frequency_chart(eda.product_statistics, least=True), product_penetration_chart(eda.product_statistics), basket_distribution_chart(eda.basket_distribution), basket_type_chart(eda.basket_types)):
        assert '"data"' in figure.to_json()
    pd.testing.assert_frame_equal(eda.product_statistics, saved)


def test_mining_charts_types_labels_values_and_serialization(mining):
    from src.visualization import frequent_itemsets_chart, itemset_length_chart, rule_ranking_chart, rule_scatter_chart, association_network_chart
    item_chart = frequent_itemsets_chart(mining.itemsets,2)
    assert item_chart.data[0].type == "bar" and item_chart.data[0].orientation == "h"
    assert list(item_chart.data[0].x) == [60,60]
    assert list(item_chart.data[0].y) == ["Cable", "Mouse"]
    length_chart = itemset_length_chart(mining.itemsets)
    assert list(length_chart.data[0].x) == [1,2,3] and list(length_chart.data[0].y) == [3,3,1]
    lift_chart = rule_ranking_chart(mining.rules,3)
    confidence_chart = rule_ranking_chart(mining.rules,3,metric="confidence")
    scatter = rule_scatter_chart(mining.rules,4)
    network = association_network_chart(mining.rules,4)
    assert lift_chart.data[0].type == confidence_chart.data[0].type == "bar"
    assert max(confidence_chart.data[0].x) == 100
    assert scatter.data[0].type == "scatter" and len(scatter.data[0].x) == 4
    assert network.data[-1].mode == "markers+text"
    for figure in [item_chart,length_chart,lift_chart,confidence_chart,scatter,network]:
        assert '"data"' in figure.to_json()


@pytest.mark.parametrize("chart", ["items","length","lift","confidence","scatter","network"])
def test_empty_mining_charts(chart):
    from src.analysis import run_association_analysis
    from src.visualization import frequent_itemsets_chart, itemset_length_chart, rule_ranking_chart, rule_scatter_chart, association_network_chart
    empty = run_association_analysis(pd.DataFrame())
    figure = {
        "items":lambda:frequent_itemsets_chart(empty.itemsets),
        "length":lambda:itemset_length_chart(empty.itemsets),
        "lift":lambda:rule_ranking_chart(empty.rules),
        "confidence":lambda:rule_ranking_chart(empty.rules,metric="confidence"),
        "scatter":lambda:rule_scatter_chart(empty.rules),
        "network":lambda:association_network_chart(empty.rules),
    }[chart]()
    assert not figure.data and "No matching" in figure.layout.annotations[0].text


def test_network_preserves_bundles_direction_and_limits(mining):
    from src.visualization import association_network_chart
    from src.analysis import display_itemset
    selected = mining.rules.loc[mining.rules["antecedent_length"].eq(2)].head(1)
    rule = selected.iloc[0]
    figure = association_network_chart(selected)
    labels = set(figure.data[-1].customdata)
    assert labels == {display_itemset(rule["antecedents"]),display_itemset(rule["consequents"])}
    assert len(figure.data) == 2  # One directed whole-rule edge, two whole-itemset nodes.
    assert len(figure.layout.annotations) == 1 and figure.layout.annotations[0].arrowhead == 3
    assert f"{display_itemset(rule['antecedents'])} → {display_itemset(rule['consequents'])}" in figure.layout.annotations[0].hovertext
    limited = association_network_chart(mining.rules,top_n=2,max_nodes=2)
    assert len(limited.data[-1].x) <= 2 and len(limited.layout.annotations) <= 2
    repeat = association_network_chart(selected)
    assert figure.to_json() == repeat.to_json()


def test_nonfinite_metrics_do_not_break_rule_charts(mining):
    import numpy as np
    from src.visualization import rule_ranking_chart, rule_scatter_chart, association_network_chart
    rules = mining.rules.copy(deep=True)
    rules.loc[0,"lift"] = np.inf
    rules.loc[1,"confidence"] = np.nan
    for figure in [rule_ranking_chart(rules),rule_ranking_chart(rules,metric="confidence"),rule_scatter_chart(rules),association_network_chart(rules)]:
        assert '"data"' in figure.to_json()
    assert all(np.isfinite(rule_scatter_chart(rules).data[0].marker.color))


def test_mining_figures_change_with_dataset(mining):
    from src.analysis import run_association_analysis
    from src.visualization import frequent_itemsets_chart,rule_ranking_chart
    second=run_association_analysis(pd.DataFrame({"Shirt":[True],"Hat":[True]}))
    assert "Cable" in " ".join(frequent_itemsets_chart(mining.itemsets).data[0].y)
    assert "Cable" not in " ".join(frequent_itemsets_chart(second.itemsets).data[0].y)
    assert "Hat" in " ".join(rule_ranking_chart(second.rules).data[0].y)


def test_opportunity_chart_order_limits_and_empty():
    from src.insights import BUNDLE, CROSS, Insight
    from src.visualization import opportunity_chart
    rows = [Insight(category, ("A", p), count, count / 100, ("A",), (p,), .6, lift, .3)
            for category in (CROSS, BUNDLE)
            for p, count, lift in [("Cable", 15, 1.5), ("Monitor", 10, 2.4)]]
    sales = opportunity_chart(rows, CROSS, 1)
    bundles = opportunity_chart(rows, BUNDLE)
    assert list(sales.data[0].x) == [2.4] and "A → Monitor" in sales.data[0].y[0]
    assert list(bundles.data[0].x) == [15, 10] and "Cable" in bundles.data[0].customdata[0]
    assert "Monitor" in sales.to_json() and not opportunity_chart([], CROSS).data
