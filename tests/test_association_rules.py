"""Hand-calculated retail fixtures verify mining mathematics and safeguards."""

from dataclasses import replace
import math

import pandas as pd
import pytest

from src import analysis
from src.analysis import (
    DEFAULT_MINING_LIMITS, generate_association_rules, mine_frequent_itemsets,
    run_association_analysis, select_rules,
)
from src.data_loader import DatasetError


@pytest.fixture
def electronics():
    # Five baskets: ABC, AB, A, B, C. A=Cable, B=Mouse, C=Stand.
    return pd.DataFrame({"Cable": [1, 1, 1, 0, 0], "Mouse": [1, 1, 0, 1, 0], "Stand": [1, 0, 0, 0, 1]}, dtype=bool, index=["001", "002", "003", "004", "005"])


def get_rule(rules, left, right):
    return rules.loc[rules["antecedents"].eq(frozenset(left)) & rules["consequents"].eq(frozenset(right))].iloc[0]


def test_itemsets_support_counts_and_preservation(electronics):
    saved = electronics.copy(deep=True)
    itemsets = mine_frequent_itemsets(electronics, .2, 3)
    assert len(itemsets) == 7
    supports = dict(zip(itemsets["itemsets"], itemsets["support"]))
    assert supports[frozenset(["Cable"])] == .6
    assert supports[frozenset(["Cable", "Mouse"]) ] == .4
    assert supports[frozenset(["Cable", "Mouse", "Stand"]) ] == .2
    assert dict(zip(itemsets["itemsets"], itemsets["occurrence_count"]))[frozenset(["Cable", "Mouse"])] == 2
    assert itemsets["length"].value_counts().to_dict() == {1: 3, 2: 3, 3: 1}
    assert not itemsets["itemset_label"].str.contains("frozenset").any()
    pd.testing.assert_frame_equal(electronics, saved)


def test_rule_metrics_independently_hand_calculated(electronics):
    result = run_association_analysis(electronics, .2, 0.0, 0.0, 3)
    assert len(result.rules) == 12
    rule = get_rule(result.rules, ["Cable"], ["Mouse"])
    assert rule["antecedent support"] == rule["consequent support"] == .6
    assert rule["support"] == .4
    assert rule["confidence"] == pytest.approx(2/3)
    assert rule["lift"] == pytest.approx(10/9)
    assert rule["leverage"] == pytest.approx(.04)
    assert rule["conviction"] == pytest.approx(1.2)
    assert rule["antecedent_length"] == rule["consequent_length"] == 1 and rule["length"] == 2


def test_multi_product_sides_direction_and_infinite_conviction(electronics):
    rules = run_association_analysis(electronics, .2, 0, 0, 3).rules
    bundle = get_rule(rules, ["Cable", "Mouse"], ["Stand"])
    reverse = get_rule(rules, ["Stand"], ["Cable", "Mouse"])
    assert bundle["confidence"] == reverse["confidence"] == .5
    assert bundle["antecedent_length"] == reverse["consequent_length"] == 2
    assert bundle["lift"] == 1.25
    certain = get_rule(rules, ["Cable", "Stand"], ["Mouse"])
    assert certain["confidence"] == 1 and math.isinf(certain["conviction"])
    assert all(bool(a) and bool(c) and a.isdisjoint(c) for a, c in zip(rules["antecedents"], rules["consequents"]))
    assert not rules.duplicated(["antecedents", "consequents"]).any()


def test_positive_negative_and_neutral_association(electronics):
    rules = run_association_analysis(electronics, .2, 0, 0, 3).rules
    assert get_rule(rules, ["Cable"], ["Mouse"])["lift"] > 1
    negative = get_rule(rules, ["Mouse"], ["Stand"])
    assert negative["confidence"] == pytest.approx(1/3)
    assert negative["lift"] == pytest.approx(5/6)
    independent = pd.DataFrame({"A": [1, 1, 0, 0], "B": [1, 0, 1, 0]}, dtype=bool)
    rule = run_association_analysis(independent, .25, 0, 0, 2).rules.iloc[0]
    assert rule["lift"] == 1 and rule["leverage"] == 0 and rule["conviction"] == 1


def test_threshold_and_length_filters(electronics):
    assert len(mine_frequent_itemsets(electronics, .4, 3)) == 4
    assert mine_frequent_itemsets(electronics, .2, 1)["length"].eq(1).all()
    assert run_association_analysis(electronics, .2, .7, 0, 3).rules["confidence"].eq(1).all()
    assert run_association_analysis(electronics, .2, 0, 1, 3).rules["lift"].ge(1).all()
    assert run_association_analysis(electronics, .2, 0, 2, 3).rules.empty
    assert run_association_analysis(electronics, .9, 0, 0, 3).itemsets.empty


def test_sorting_filtering_and_determinism(electronics):
    result = run_association_analysis(electronics, .2, 0, 0, 3)
    permuted = electronics.iloc[::-1, ::-1]
    other = run_association_analysis(permuted, .2, 0, 0, 3)
    pd.testing.assert_frame_equal(result.itemsets, other.itemsets)
    pd.testing.assert_frame_equal(result.rules, other.rules)
    filtered = select_rules(result.rules, product="Stand", sort_by="confidence", top_n=2)
    assert len(filtered) == 2 and filtered["confidence"].is_monotonic_decreasing
    assert all("Stand" in a or "Stand" in c for a, c in zip(filtered["antecedents"], filtered["consequents"]))
    assert select_rules(result.rules, product="Nonexistent").empty
    for metric in ("support", "confidence", "lift", "leverage"):
        assert select_rules(result.rules, sort_by=metric, top_n=None)[metric].is_monotonic_decreasing


@pytest.mark.parametrize("kwargs", [
    {"min_support": 0}, {"min_support": .0001}, {"min_support": float('nan')},
    {"min_support": True}, {"min_support": 1.1}, {"max_len": 0}, {"max_len": 5},
    {"max_len": 2.5}, {"min_confidence": -.1}, {"min_confidence": 1.1},
    {"min_confidence": float('inf')}, {"min_lift": -1}, {"min_lift": float('nan')},
])
def test_invalid_parameters_before_apriori(monkeypatch, electronics, kwargs):
    def forbidden(*args, **kw):
        raise AssertionError("Apriori ran before parameter validation")
    monkeypatch.setattr(analysis, "apriori", forbidden)
    with pytest.raises(DatasetError):
        run_association_analysis(electronics, **kwargs)


@pytest.mark.parametrize("matrix", [None, pd.DataFrame({"A": [2]}), pd.DataFrame({"A": [None]}), pd.DataFrame([[True,False]],columns=["A","A"]), pd.DataFrame({" A ":[True]})])
def test_invalid_matrices(matrix):
    with pytest.raises(DatasetError):
        mine_frequent_itemsets(matrix)


def test_single_product_single_transaction_and_empty():
    single = run_association_analysis(pd.DataFrame({"Cable": [True]}))
    assert len(single.itemsets) == 1 and single.rules.empty and single.applied_parameters[-1] == 1
    full = run_association_analysis(pd.DataFrame({"Cable": [True], "Mouse": [True]}))
    assert len(full.itemsets) == 3 and len(full.rules) == 2
    assert full.rules["conviction"].map(math.isinf).all()
    empty = run_association_analysis(pd.DataFrame())
    assert empty.itemsets.empty and empty.rules.empty


@pytest.mark.parametrize("limit", ["max_candidates", "max_itemsets", "max_work", "max_matrix_cells"])
def test_preflight_limits_reject_before_apriori(electronics, monkeypatch, limit):
    def forbidden(*args, **kwargs):
        raise AssertionError("Unsafe mining was started")
    monkeypatch.setattr(analysis, "apriori", forbidden)
    with pytest.raises(DatasetError, match="safeguard"):
        mine_frequent_itemsets(electronics, .2, 3, limits=replace(DEFAULT_MINING_LIMITS, **{limit:1}))


def test_rule_count_guard_before_library(electronics, monkeypatch):
    itemsets = mine_frequent_itemsets(electronics, .2, 3)
    def forbidden(*args, **kwargs):
        raise AssertionError("Unsafe rule generation was started")
    monkeypatch.setattr(analysis, "association_rules", forbidden)
    with pytest.raises(DatasetError, match="rule safeguard"):
        generate_association_rules(itemsets, len(electronics), limits=replace(DEFAULT_MINING_LIMITS,max_rules=1))


def test_incomplete_itemset_supports_and_invalid_sort(electronics):
    itemsets = mine_frequent_itemsets(electronics, .2, 3)
    with pytest.raises(DatasetError, match="incomplete"):
        generate_association_rules(itemsets[itemsets["length"].gt(1)],5)
    rules = run_association_analysis(electronics,.2,0,0).rules
    with pytest.raises(DatasetError):
        select_rules(rules, sort_by="revenue")
    with pytest.raises(DatasetError):
        select_rules(rules, top_n=0)


def test_nullable_boolean_matrix_and_null_rejection():
    matrix=pd.DataFrame({"Cable":pd.Series([True,False],dtype="boolean"),"Mouse":pd.Series([True,True],dtype="boolean")})
    saved=matrix.copy(deep=True)
    result=run_association_analysis(matrix)
    assert len(result.itemsets)==3 and len(result.rules)==2
    pd.testing.assert_frame_equal(matrix,saved)
    matrix.loc[0,"Cable"]=pd.NA
    with pytest.raises(DatasetError,match="missing cells"):
        run_association_analysis(matrix)


def test_zero_row_matrix_with_named_columns():
    result=run_association_analysis(pd.DataFrame(columns=["Cable","Mouse"]))
    assert result.itemsets.empty and result.rules.empty
