"""Tests for CSV validation, schema mapping, and the real bundled dataset."""

import csv
import hashlib
import io
import json

import pandas as pd
import pytest

from src import data_loader
from src.data_loader import (
    DatasetError,
    SAMPLE_PATH,
    dataset_summary,
    load_sample_dataset,
    mapping_is_confident,
    normalize_columns,
    read_uploaded_csv,
    suggest_columns,
)


@pytest.fixture
def csv_bytes():
    return b"transaction_id,product\n001,Milk\n001,Bread\n002,Eggs\n"


def test_builtin_dataset_matches_original_baskets_and_provenance(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    frame = load_sample_dataset()
    manifest = json.loads((SAMPLE_PATH.parent / "provenance.json").read_text(encoding="utf-8"))
    stats = dataset_summary(frame)
    for key in ("rows", "columns", "transactions", "products"):
        assert stats[key] == manifest["statistics"][key]
    assert hashlib.sha256(SAMPLE_PATH.read_bytes()).hexdigest() == manifest["output_sha256"]
    source = SAMPLE_PATH.parent / "source"
    for name, metadata in manifest["source_files"].items():
        assert hashlib.sha256((source / name).read_bytes()).hexdigest() == metadata["sha256"]
    with (source / "Groceries.labels").open(encoding="utf-8", newline="") as file:
        labels = [row[1] for row in csv.reader(file, delimiter="\t")]
    expected = []
    for number, line in enumerate((source / "Groceries.data").read_text().splitlines(), 1):
        expected.extend((str(number), label) for label, value in zip(labels, line.split()) if int(value) > 0)
    assert list(frame.itertuples(index=False, name=None)) == expected


def test_valid_csv_preserves_ids_and_relationships(csv_bytes):
    frame = normalize_columns(read_uploaded_csv(csv_bytes, filename="orders.CSV"))
    assert frame.to_dict("list") == {"transaction_id": ["001", "001", "002"], "product": ["Milk", "Bread", "Eggs"]}
    assert list(frame.columns) == ["transaction_id", "product"]
    assert all(isinstance(dtype, pd.StringDtype) for dtype in frame.dtypes)


def test_mapping_selects_columns_without_modifying_input():
    raw = read_uploaded_csv(b"Basket,Goods,Price\n009,Tea,2.50\n009,Cake,3.00\n")
    original = raw.copy(deep=True)
    result = normalize_columns(raw, "Basket", "Goods")
    assert result.to_dict("list") == {"transaction_id": ["009", "009"], "product": ["Tea", "Cake"]}
    pd.testing.assert_frame_equal(raw, original)


@pytest.mark.parametrize("headers,expected", [
    ("transaction_id,product", ("transaction_id", "product")),
    (" Transaction_ID ,Product", (" Transaction_ID ", "Product")),
    ("InvoiceNo,Description", ("InvoiceNo", "Description")),
    ("basket,goods", ("basket", "goods")),
    ("invoice,order_id,product", (None, "product")),
])
def test_column_suggestions(headers, expected):
    frame = pd.DataFrame(columns=headers.split(","))
    assert suggest_columns(frame) == expected


def test_semantic_mapping_prefers_transaction_and_product_fields_over_dates_and_prices():
    frame = pd.DataFrame({
        "Order Date": ["2026-01-01", "2026-01-02", "2026-01-03"],
        "Basket Reference": ["B1", "B1", "B2"],
        "Merchandise SKU": ["A-1", "B-2", "A-1"],
        "Unit Price": ["2.00", "3.00", "2.00"],
    })
    assert suggest_columns(frame) == ("Basket Reference", "Merchandise SKU")


def test_customer_demographics_are_not_guessed_as_transaction_and_product_fields():
    frame = pd.DataFrame({
        "User_ID": [1001, 1002, 1003, 1004],
        "Gender": ["F", "M", "F", "M"],
        "Product_ID": ["P01", "P02", "P03", "P01"],
        "Product_Category": ["Auto", "Food", "Auto", "Food"],
    })
    assert suggest_columns(frame) == (None, "Product_ID")
    assert not mapping_is_confident(frame, *suggest_columns(frame))


def test_breadbasket_style_headers_choose_transaction_and_item_not_date_time():
    frame = pd.DataFrame({
        "Transaction": ["1", "1", "2", "2"],
        "Item": ["Tea", "Bread", "Tea", "Butter"],
        "Date": ["2025-01-01", "2025-01-01", "2025-01-02", "2025-01-02"],
        "Time": ["09:10", "09:10", "11:30", "11:30"],
        "Price": ["2.50", "1.25", "2.50", "3.00"],
        "Quantity": ["1", "1", "2", "1"],
    })
    transaction, product = suggest_columns(frame)
    assert (transaction, product) == ("Transaction", "Item")
    assert mapping_is_confident(frame, transaction, product)


def test_camel_case_product_name_header_is_detected_with_basket_id():
    frame = pd.DataFrame({
        "BasketID": ["B1", "B1", "B2", "B2", "B3"],
        "ProductName": ["Alpha", "Beta", "Alpha", "Beta", "Gamma"],
    })
    transaction, product = suggest_columns(frame)
    assert (transaction, product) == ("BasketID", "ProductName")
    assert mapping_is_confident(frame, transaction, product)


def test_generic_headers_require_explicit_mapping_confirmation():
    frame = pd.DataFrame({"Field A": ["01", "01", "02"], "Field B": ["Cable", "Adapter", "Cable"]})
    transaction, product = suggest_columns(frame)
    assert transaction is None and product is None
    assert not mapping_is_confident(frame, "Field A", "Field B")


def test_clear_larger_data_pattern_can_suggest_a_pair_without_header_aliases():
    frame = pd.DataFrame({
        "Field A": [f"T{transaction}" for transaction in range(1, 21) for _ in range(2)],
        "Field B": [f"Product {index % 5}" for index in range(40)],
    })
    assert suggest_columns(frame) == ("Field A", "Field B")
    assert mapping_is_confident(frame, *suggest_columns(frame))


def test_date_price_and_quantity_fields_are_not_confident_product_roles():
    frame = pd.DataFrame({"OrderID": ["1", "1", "2"], "Date": ["2026-01-01", "2026-01-01", "2026-01-02"],
                          "Time": ["09:10", "09:10", "10:00"], "Price": ["1", "2", "1"],
                          "Quantity": ["1", "2", "1"]})
    assert suggest_columns(frame) == ("OrderID", None)
    assert not mapping_is_confident(frame, "OrderID", "Date")


def test_date_mapping_warning_and_non_date_product_labels():
    frame = pd.DataFrame({"order_id": ["01", "01", "02"],
                          "product": ["2024-01-01", "2024-01-02", "2024-01-03"]})
    warnings = data_loader.column_mapping_warnings(frame, "order_id", "product")
    assert len(warnings) == 1 and "product" in warnings[0] and "dates" in warnings[0]
    transaction_warning = data_loader.column_mapping_warnings(frame, "product", "order_id")
    assert any("'product'" in warning and "transaction identifier" in warning for warning in transaction_warning)
    assert not data_loader.column_mapping_warnings(
        pd.DataFrame({"transaction_id": ["20240101", "20240102"], "product": ["SKU-1", "SKU-2"]}),
        "transaction_id", "product")


@pytest.mark.parametrize("transaction,product,message", [
    ("missing", "product", "Missing required columns"),
    ("transaction_id", "absent", "Missing required columns"),
    ("product", "product", "must be different"),
    (None, "product", "Select both"),
])
def test_invalid_column_mappings(csv_bytes, transaction, product, message):
    with pytest.raises(DatasetError, match=message):
        normalize_columns(read_uploaded_csv(csv_bytes), transaction, product)


@pytest.mark.parametrize("content,message", [
    (b"", "empty"),
    (b" \r\n\t", "empty"),
    (b"transaction_id,product\n", "no data rows"),
    (b"transaction_id,product\n\n", "no data rows"),
    (b"product\nMilk\n", "at least two"),
    (b"transaction_id;product\n1;Milk", "comma-separated"),
    (b"transaction_id,product\n1,Milk,extra\n", "fields"),
    (b"transaction_id,product\n1\n", "fields"),
    (b'transaction_id,product\n1,"Milk\n', "malformed"),
    (b'transaction_id,product\n1,"Milk"oops\n', "malformed"),
    (b"id,ID\n1,Milk", "unique"),
    (b"id, id \n1,Milk", "unique"),
    (b"id,\n1,Milk", "nonempty"),
    (b"id,item\n1,Milk\x00", "binary or corrupted"),
    (b"PK\x03\x04not-a-csv", "not a plain-text CSV"),
    (b'%PDF-1.7\n', "not a plain-text CSV"),
])
def test_invalid_and_empty_csvs(content, message):
    with pytest.raises(DatasetError, match=message):
        read_uploaded_csv(content)


def test_wrong_file_extension(csv_bytes):
    with pytest.raises(DatasetError, match=".csv file"):
        read_uploaded_csv(csv_bytes, filename="orders.xlsx")


def test_stream_is_rewound(csv_bytes):
    stream = io.BytesIO(csv_bytes)
    stream.read()
    pd.testing.assert_frame_equal(read_uploaded_csv(stream), read_uploaded_csv(stream))


def test_unreadable_stream():
    stream = io.BytesIO()
    stream.close()
    with pytest.raises(DatasetError, match="could not be read"):
        read_uploaded_csv(stream)


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-16", "cp1252"])
def test_supported_encodings(encoding):
    data = "transaction_id,product\n001,Café\n".encode(encoding)
    assert read_uploaded_csv(data, encoding=encoding).iloc[0]["product"] == "Café"


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "cp1252", "latin-1"])
def test_automatic_encoding_detection(encoding):
    text = "transaction_id,product\n001,Café\n"
    data = text.encode(encoding)
    assert read_uploaded_csv(data).iloc[0]["product"] == "Café"


def test_encoding_error_and_unsupported_encoding():
    assert read_uploaded_csv(b"id,item\n1,Caf\xe9\n").iloc[0]["item"] == "Café"
    assert "Café" in data_loader.decode_csv(b"id,item\n1,Caf\xe9\n")
    with pytest.raises(DatasetError, match="cannot be decoded"):
        read_uploaded_csv(b"id,item\n1,Caf\xe9\n", encoding="utf-8-sig")
    with pytest.raises(DatasetError, match="Unsupported encoding"):
        read_uploaded_csv(b"id,item\n1,Tea", encoding="unsupported")


def test_upload_size_limit(monkeypatch, csv_bytes):
    monkeypatch.setattr(data_loader, "MAX_UPLOAD_BYTES", 10)
    with pytest.raises(DatasetError, match="40 MB limit"):
        read_uploaded_csv(csv_bytes)


def test_quoted_commas_newlines_and_bom():
    content = '\ufefftransaction_id,product\r\n001,"Milk, whole"\r\n002,"Tea\nGreen"\r\n'.encode("utf-8")
    assert read_uploaded_csv(content)["product"].tolist() == ["Milk, whole", "Tea\nGreen"]


def test_raw_values_and_duplicates_are_retained():
    frame = normalize_columns(read_uploaded_csv(b"transaction_id,product\n001, Milk \n001, Milk \n,NA\n002,\n , \n"))
    assert len(frame) == 5
    assert frame["product"].tolist() == [" Milk ", " Milk ", "NA", "", " "]
    assert dataset_summary(frame) == {"rows": 5, "columns": 2, "transactions": 2, "products": 2, "blank_transaction_id": 2, "blank_product": 2}


def test_empty_dataframe_and_duplicate_columns_rejected():
    with pytest.raises(DatasetError, match="no data rows"):
        normalize_columns(pd.DataFrame())
    with pytest.raises(DatasetError, match="unique"):
        normalize_columns(pd.DataFrame([[1, 2]], columns=["id", "id"]), "id", "id")


def test_missing_sample_file(monkeypatch, tmp_path):
    monkeypatch.setattr(data_loader, "SAMPLE_PATH", tmp_path / "missing.csv")
    with pytest.raises(DatasetError, match="could not be opened"):
        load_sample_dataset()


def test_40_mb_csv_boundary_rejects_oversized_before_decoding():
    from src.data_loader import MAX_UPLOAD_BYTES, decode_csv
    assert MAX_UPLOAD_BYTES == 40 * 1024 * 1024
    payload = b"transaction_id,product\n1,Tea\n"
    accepted = payload + b" " * (MAX_UPLOAD_BYTES - len(payload))
    assert decode_csv(accepted).startswith("transaction_id,product")
    with pytest.raises(DatasetError, match="40 MB"):
        decode_csv(accepted + b" ")
