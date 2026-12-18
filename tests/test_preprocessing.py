"""Verify cleaning accounting, basket relationships, and bounded Boolean encoding."""

import numpy as np
import pandas as pd
import pytest

from src import preprocessing
from src.data_loader import DatasetError, load_sample_dataset
from src.preprocessing import clean_dataset, encode_transactions, group_transactions


def records(pairs):
    return pd.DataFrame(pairs, columns=["transaction_id", "product"])


def test_valid_dataset_and_input_preservation():
    original = records([("001", "Tea"), ("A-1", "Soup")])
    original["quantity"] = [4, 2]
    original.index = [7, 19]
    saved = original.copy(deep=True)
    cleaned, report = clean_dataset(original)
    pd.testing.assert_frame_equal(original, saved)
    assert cleaned.to_dict("list") == {"transaction_id": ["001", "A-1"], "product": ["Tea", "Soup"]}
    assert list(cleaned.index) == [0, 1]
    assert all(isinstance(dtype, pd.StringDtype) for dtype in cleaned.dtypes)
    assert report.status == "unchanged" and not report.warnings
    assert report.original_rows == report.cleaned_rows == 2


@pytest.mark.parametrize("missing", [None, pd.NA, np.nan, "", " ", "\t\r\n"])
@pytest.mark.parametrize("column", ["transaction_id", "product"])
def test_null_blank_and_whitespace_required_values(column, missing):
    frame = records([("001", "Tea"), ("002", "Soup")])
    frame.loc[1, column] = missing
    cleaned, report = clean_dataset(frame)
    assert cleaned.to_dict("list") == {"transaction_id": ["001"], "product": ["Tea"]}
    assert report.invalid_rows_removed == report.total_rows_removed == 1
    assert report.duplicate_rows_removed == 0


def test_report_does_not_double_count_and_deduplicates_after_trimming():
    frame = records([
        (" 001 ", " Tea "), ("001", "Tea"), ("001", "Soup"), ("002", "Tea"),
        (None, None), (None, None), ("  ", ""), ("003", None), (None, "Bread"),
    ])
    cleaned, report = clean_dataset(frame)
    assert list(cleaned.itertuples(index=False, name=None)) == [("001", "Tea"), ("001", "Soup"), ("002", "Tea")]
    assert report.original_rows == 9 and report.cleaned_rows == 3
    assert report.invalid_rows_removed == 5
    assert report.duplicate_rows_removed == 1
    assert report.total_rows_removed == 6
    assert report.total_rows_removed == report.invalid_rows_removed + report.duplicate_rows_removed
    assert report.original_rows == report.cleaned_rows + report.total_rows_removed
    assert (report.original_transactions, report.cleaned_transactions) == (4, 2)
    assert (report.original_products, report.cleaned_products) == (4, 2)
    assert report.trimmed_rows == 2 and report.status == "cleaned"
    assert report.warnings


def test_meaningful_labels_and_id_spellings_stay_distinct():
    pairs = [("001", "USB-C Cable"), ("1", "USB-C Cable"), ("1.0", "usb-c cable"), ("A-1", "USB-C  Cable"), ("a-1", "NA"), ("null", "None")]
    cleaned, report = clean_dataset(records(pairs))
    assert list(cleaned.itertuples(index=False, name=None)) == pairs
    assert report.total_rows_removed == 0
    assert report.cleaned_transactions == 6 and report.cleaned_products == 5


def test_numeric_input_ids_are_text_without_numeric_coercion():
    cleaned, _ = clean_dataset(records([(10, "Tea"), (20, "Tea")]))
    assert cleaned["transaction_id"].tolist() == ["10", "20"]


def test_products_repeat_across_transactions_but_not_within_baskets():
    cleaned, report = clean_dataset(records([("B2", "Tea"), ("B2", "Tea"), ("A1", "Tea"), ("B2", "Soup")]))
    assert report.duplicate_rows_removed == 1 and len(cleaned) == 3
    baskets = group_transactions(cleaned)
    assert baskets.to_dict() == {"A1": ("Tea",), "B2": ("Soup", "Tea")}
    assert baskets.index.name == "transaction_id" and baskets.name == "products"


def test_correct_boolean_matrix_and_deterministic_order():
    cleaned, _ = clean_dataset(records([("B2", "Tea"), ("001", "Soup"), ("10", "Tea"), ("B2", "Soup")]))
    matrix = encode_transactions(group_transactions(cleaned))
    expected = pd.DataFrame([[True, False], [False, True], [True, True]], index=pd.Index(["001", "10", "B2"], dtype="string", name="transaction_id"), columns=["Soup", "Tea"])
    pd.testing.assert_frame_equal(matrix, expected)
    shuffled = cleaned.sample(frac=1, random_state=7)
    pd.testing.assert_frame_equal(matrix, encode_transactions(group_transactions(shuffled)))
    assert all(dtype == np.dtype(bool) for dtype in matrix.dtypes)
    assert int(matrix.to_numpy().sum()) == len(cleaned)


def test_group_and_encoder_defend_against_repeated_purchases():
    frame = records([("001", "Tea"), ("001", "Tea")])
    assert group_transactions(frame).iloc[0] == ("Tea",)
    matrix = encode_transactions(pd.Series([("Tea", "Tea")], index=["001"]))
    assert matrix.shape == (1, 1) and matrix.iloc[0, 0]


@pytest.mark.parametrize("pairs,shape", [
    ([("A", "Tea")], (1, 1)),
    ([("A", "Tea"), ("A", "Soup")], (1, 2)),
    ([("A", "Tea"), ("B", "Tea")], (2, 1)),
])
def test_single_transaction_and_product_datasets(pairs, shape):
    cleaned, _ = clean_dataset(records(pairs))
    matrix = encode_transactions(group_transactions(cleaned))
    assert matrix.shape == shape and matrix.to_numpy().all()


@pytest.mark.parametrize("pairs", [[], [(None, "Tea"), (" ", None), ("A", "")]])
def test_empty_after_cleaning_has_report_and_cannot_be_grouped(pairs):
    cleaned, report = clean_dataset(records(pairs))
    assert cleaned.empty and list(cleaned.columns) == ["transaction_id", "product"]
    assert report.status == "empty" and report.warnings
    assert report.cleaned_rows == report.cleaned_transactions == report.cleaned_products == 0
    assert report.total_rows_removed == report.original_rows
    with pytest.raises(DatasetError, match="No valid records"):
        group_transactions(cleaned)


@pytest.mark.parametrize("frame,message", [
    (pd.DataFrame({"product": ["Tea"]}), "Missing required columns"),
    (pd.DataFrame({"transaction_id": ["A"]}), "Missing required columns"),
    (pd.DataFrame([["A", "Tea"]], columns=["product", "product"]), "unique"),
    (None, "no data rows"),
])
def test_invalid_schema(frame, message):
    with pytest.raises(DatasetError, match=message):
        clean_dataset(frame)


def test_group_requires_cleaned_values():
    with pytest.raises(DatasetError, match="Run clean_dataset"):
        group_transactions(records([(" A ", "Tea")]))


@pytest.mark.parametrize("limits,message", [
    ({"max_cells": 3}, "memory safeguard"),
    ({"max_transactions": 1}, "transaction limit"),
    ({"max_products": 1}, "product limit"),
])
def test_memory_safeguards_run_before_dense_allocation(monkeypatch, limits, message):
    baskets = pd.Series([("Tea",), ("Soup",)], index=["A", "B"])
    def allocation_forbidden(*args, **kwargs):
        raise AssertionError("A dense matrix was allocated before its size was checked")
    monkeypatch.setattr(preprocessing.np, "zeros", allocation_forbidden)
    with pytest.raises(DatasetError, match=message):
        encode_transactions(baskets, **limits)


def test_memory_budget_boundary_and_allocation_error(monkeypatch):
    baskets = pd.Series([("Tea",), ("Soup",)], index=["A", "B"])
    assert encode_transactions(baskets, max_cells=4).shape == (2, 2)
    def out_of_memory(*args, **kwargs):
        raise MemoryError("simulated")
    monkeypatch.setattr(preprocessing.np, "zeros", out_of_memory)
    with pytest.raises(DatasetError, match="not enough memory"):
        encode_transactions(baskets)


@pytest.mark.parametrize("baskets,message", [
    (pd.Series(dtype=object), "No transactions"),
    (pd.Series([("Tea",)], index=[1]), "string identifiers"),
    (pd.Series([("Tea",), ("Soup",)], index=["A", "A"]), "unique"),
    (pd.Series([()], index=["A"]), "at least one product"),
    (pd.Series([(" Tea",)], index=["A"]), "cleaned product names"),
])
def test_invalid_grouped_input(baskets, message):
    with pytest.raises(DatasetError, match=message):
        encode_transactions(baskets)


def test_invalid_memory_limit():
    with pytest.raises(DatasetError, match="positive integers"):
        encode_transactions(pd.Series([("Tea",)], index=["A"]), max_cells=0)


def test_builtin_preprocessing_preserves_every_normalized_basket():
    raw = load_sample_dataset()
    original = raw.copy(deep=True)
    cleaned, report = clean_dataset(raw)
    baskets = group_transactions(cleaned)
    matrix = encode_transactions(baskets)
    expected = {}
    for transaction, product in raw.itertuples(index=False, name=None):
        expected.setdefault(transaction.strip(), set()).add(product.strip())
    assert baskets.to_dict() == {transaction: tuple(sorted(products)) for transaction, products in expected.items()}
    for transaction, products in expected.items():
        assert set(matrix.columns[matrix.loc[transaction].to_numpy()]) == products
    assert matrix.shape == (report.cleaned_transactions, report.cleaned_products)
    assert int(matrix.to_numpy().sum()) == report.cleaned_rows
    assert all(dtype == bool for dtype in matrix.dtypes)
    pd.testing.assert_frame_equal(raw, original)
