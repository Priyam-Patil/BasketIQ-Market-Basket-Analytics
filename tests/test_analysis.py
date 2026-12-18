"""Independent expectations for transaction-level exploratory metrics."""

import pandas as pd
import pytest

from src.analysis import analyze_dataset, display_itemset, select_products
from src.data_loader import DatasetError


@pytest.fixture
def retail():
    return pd.DataFrame({
        "transaction_id": ["001", "001", "B", "C", "C", "C", "D"],
        "product": ["Cable", "Mouse", "Cable", "Cable", "Mouse", "Stand", "Adapter"],
        "quantity": [99] * 7,
    })


def test_counts_basket_metrics_and_input_preservation(retail):
    saved = retail.copy(deep=True)
    result = analyze_dataset(retail)
    metrics = result.metrics
    assert (metrics.total_transactions, metrics.unique_products, metrics.transaction_product_records) == (4, 4, 7)
    assert metrics.average_basket_size == 1.75 and metrics.median_basket_size == 1.5
    assert (metrics.minimum_basket_size, metrics.maximum_basket_size) == (1, 3)
    assert metrics.most_frequent_product == "Cable"
    assert metrics.single_product_transactions == metrics.multi_product_transactions == 2
    assert metrics.multi_product_percentage == 50
    pd.testing.assert_frame_equal(retail, saved)


def test_frequency_penetration_and_rank(retail):
    table = analyze_dataset(retail).product_statistics
    assert table["product"].tolist() == ["Cable", "Mouse", "Adapter", "Stand"]
    assert table["transaction_count"].tolist() == [3, 2, 1, 1]
    assert table["penetration_pct"].tolist() == [75.0, 50.0, 25.0, 25.0]
    assert table["rank"].tolist() == [1, 2, 3, 4]


def test_top_and_least_n_and_tie_order(retail):
    table = analyze_dataset(retail).product_statistics
    assert select_products(table, 2)["product"].tolist() == ["Cable", "Mouse"]
    least = select_products(table, 2, least=True)
    assert least["product"].tolist() == ["Adapter", "Stand"]
    assert least["rank"].tolist() == [3, 4]
    assert len(select_products(table, 100)) == len(table)


def test_basket_tables(retail):
    result = analyze_dataset(retail)
    assert result.basket_sizes.to_dict("list") == {"transaction_id": ["001", "B", "C", "D"], "basket_size": [2, 1, 3, 1]}
    assert result.basket_distribution.to_dict("list") == {"basket_size": [1, 2, 3], "transaction_count": [2, 1, 1], "percentage": [50.0, 25.0, 25.0]}
    assert result.basket_types["transaction_count"].tolist() == [2, 2]
    assert result.basket_types["percentage"].tolist() == [50.0, 50.0]


def test_presentation_itemset_format_is_readable_and_deterministic():
    assert display_itemset(frozenset({"Café", "Tea, loose"})) == "Café + Tea, loose"
    assert display_itemset(frozenset({"Tea, loose", "Café"})) == "Café + Tea, loose"


def test_duplicate_presence_and_deterministic_order(retail):
    original = analyze_dataset(retail)
    duplicated = pd.concat([retail, retail.iloc[:2], retail.iloc[:2]]).sample(frac=1, random_state=17)
    actual = analyze_dataset(duplicated)
    assert actual.metrics == original.metrics
    for field in ("product_statistics", "basket_sizes", "basket_distribution", "basket_types"):
        pd.testing.assert_frame_equal(getattr(actual, field), getattr(original, field))


@pytest.mark.parametrize("pairs,transactions,products,average,singles,multis", [
    ([("001", "Shirt")], 1, 1, 1.0, 1, 0),
    ([("001", "Shirt"), ("001", "Hat")], 1, 2, 2.0, 0, 1),
    ([("001", "Shirt"), ("X", "Shirt")], 2, 1, 1.0, 2, 0),
    ([("001", "Shirt"), ("001", "Hat"), ("X", "Shirt"), ("X", "Hat")], 2, 2, 2.0, 0, 2),
])
def test_small_and_identical_baskets(pairs, transactions, products, average, singles, multis):
    result = analyze_dataset(pd.DataFrame(pairs, columns=["transaction_id", "product"]))
    assert (result.metrics.total_transactions, result.metrics.unique_products) == (transactions, products)
    assert result.metrics.average_basket_size == result.metrics.median_basket_size == average
    assert (result.metrics.single_product_transactions, result.metrics.multi_product_transactions) == (singles, multis)
    assert all(result.product_statistics["penetration_pct"].between(0, 100))
    assert result.basket_distribution["percentage"].sum() == pytest.approx(100)


def test_empty_canonical_data():
    result = analyze_dataset(pd.DataFrame(columns=["transaction_id", "product"]))
    assert result.metrics.total_transactions == result.metrics.unique_products == result.metrics.transaction_product_records == 0
    assert result.metrics.average_basket_size == result.metrics.median_basket_size == 0
    assert result.metrics.most_frequent_product is None
    assert result.product_statistics.empty and result.basket_sizes.empty and result.basket_distribution.empty
    assert result.basket_types["transaction_count"].sum() == 0


@pytest.mark.parametrize("frame", [
    None, pd.DataFrame({"product": ["Shirt"]}),
    pd.DataFrame({"transaction_id": [None], "product": ["Shirt"]}),
    pd.DataFrame({"transaction_id": ["001"], "product": [" "]}),
    pd.DataFrame({"transaction_id": [" 001"], "product": ["Shirt"]}),
])
def test_invalid_or_unclean_input(frame):
    with pytest.raises(DatasetError):
        analyze_dataset(frame)


@pytest.mark.parametrize("top_n", [0, -1, 2.5, True, "3"])
def test_invalid_top_n(retail, top_n):
    with pytest.raises(DatasetError, match="positive integer"):
        select_products(analyze_dataset(retail).product_statistics, top_n)


def test_invalid_product_statistics():
    with pytest.raises(DatasetError, match="Product statistics"):
        select_products(pd.DataFrame({"product": ["Soup"]}))


def test_dataset_switch_has_no_state(retail):
    first = analyze_dataset(retail)
    second = analyze_dataset(pd.DataFrame({"transaction_id": ["R-1"], "product": ["Pasta"]}))
    assert second.metrics.total_transactions == 1
    assert second.product_statistics["product"].tolist() == ["Pasta"]
    assert "Pasta" not in first.product_statistics["product"].tolist()
