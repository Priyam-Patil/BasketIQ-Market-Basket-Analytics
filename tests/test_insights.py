"""Hand-counted baskets for the recommendation screens."""

from dataclasses import replace

import pandas as pd
import pytest

from src.analysis import analyze_dataset, run_association_analysis
from src.insights import BUNDLE, CROSS, PLACE, PROMO, generate_insights, rank_recommendations
from src.preprocessing import encode_transactions


def analyze(baskets, **kwargs):
    frame = pd.DataFrame([(str(i), p) for i, basket in enumerate(baskets) for p in basket],
                         columns=["transaction_id", "product"])
    eda = analyze_dataset(frame)
    return eda, run_association_analysis(encode_transactions(eda.baskets), **kwargs)


@pytest.fixture
def orders():
    return analyze([["Cable", "Mouse", "Stand"], ["Cable", "Mouse"], ["Cable"],
                    ["Mouse"], ["Stand"]], min_lift=0, min_confidence=0)


def test_before_mining_and_behavior(orders):
    eda, _ = orders
    report = generate_insights(eda)
    assert report.state == "not_run" and not report.recommendations
    sizes, mix, product = report.observations[:3]
    assert "1.60" in sizes.explanation and "median was 1" in sizes.explanation
    assert (mix.occurrence_count, mix.support) == (2, .4)
    assert (product.products, product.occurrence_count, product.support) == (("Cable",), 3, .6)


def test_directed_cross_sell_metrics_and_excluded_single_observations(orders):
    report = generate_insights(*orders)
    assert report.state == "ready"
    cross = rank_recommendations(report.recommendations, category=CROSS)
    assert [(r.antecedents, r.consequents) for r in cross] == [
        (("Cable",), ("Mouse",)), (("Mouse",), ("Cable",))]
    for row in cross:
        assert row.occurrence_count == 2 and row.support == .4
        assert row.confidence == pytest.approx(2 / 3)
        assert row.lift == pytest.approx(10 / 9)
        assert "Cable" in row.action and "Mouse" in row.explanation
    assert all("Stand" not in r.products for r in report.recommendations)


@pytest.mark.parametrize("category", [BUNDLE, PLACE, PROMO])
def test_reversed_rules_create_one_experiment_per_set(orders, category):
    selected = rank_recommendations(generate_insights(*orders).recommendations, category=category)
    assert len(selected) == 1
    assert selected[0].products == ("Cable", "Mouse")
    assert selected[0].occurrence_count == 2


def test_multi_product_sides_remain_whole():
    report = generate_insights(*analyze(["ABCD", "ABCD", "AB", "CD", "E"], max_len=4))
    cross = rank_recommendations(report.recommendations, category=CROSS)
    assert any(r.antecedents == ("A", "B") and r.consequents == ("C", "D") for r in cross)
    assert any(r.antecedents == ("C", "D") and r.consequents == ("A", "B") for r in cross)
    assert all(len(r.products) == 2 for r in report.recommendations if r.category == PLACE)
    assert sum(r.products == tuple("ABCD") and r.category == BUNDLE for r in report.recommendations) == 1


@pytest.mark.parametrize("baskets,kwargs,state", [
    (["A", "B"], {"min_support": .9}, "no_itemsets"),
    (["A", "A"], {}, "no_rules"),
    (["AB", "AB", "A", "A", "B", "B", "C", "C"], {}, "no_positive"),
    (["AB", "AB", "A", "A", "B", "B"], {"min_lift": 0}, "no_positive"),
    (["AB", "C", "D", "E"], {}, "no_positive"),
    (["AB", "AB", "A", "B", "C"], {"min_confidence": .8}, "no_rules"),
])
def test_empty_and_unsuitable_states(baskets, kwargs, state):
    report = generate_insights(*analyze(baskets, **kwargs))
    assert report.state == state and not report.recommendations
    assert report.observations


def test_perfect_confidence_does_not_imply_promo_headroom():
    report = generate_insights(*analyze(["AB", "AB", "C"]))
    assert {r.category for r in report.recommendations} == {CROSS, BUNDLE, PLACE}


def test_deterministic_ranking_filter_and_top_n(orders):
    eda, result = orders
    rows = generate_insights(eda, result).recommendations
    reversed_result = replace(result, rules=result.rules.iloc[::-1], itemsets=result.itemsets.iloc[::-1])
    assert generate_insights(eda, reversed_result).recommendations == rows
    assert rank_recommendations(rows, product="Cab") == []
    assert rank_recommendations(rows, category=CROSS, product="Mouse", top_n=1) == rows[:1]
    higher = replace(rows[1], lift=3, confidence=.8, support=.2, occurrence_count=1)
    for metric in ("lift", "confidence"):
        assert rank_recommendations([rows[0], higher], sort_by=metric)[0] == higher
    assert rank_recommendations([higher, rows[0]])[0] == rows[0]
    with pytest.raises(ValueError):
        rank_recommendations(rows, top_n=0)
    with pytest.raises(ValueError):
        rank_recommendations(rows, sort_by="profit")
