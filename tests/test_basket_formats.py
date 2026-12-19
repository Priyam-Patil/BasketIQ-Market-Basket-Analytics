"""Cross-format equivalence tests using the same four baskets throughout."""

import csv
from io import BytesIO, StringIO
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook
from streamlit.testing.v1 import AppTest

from src import basket_formats as fmt, exports, insights, reporting
from src.data_loader import DatasetError

CASES = [
    (fmt.PAIRS, "OrderID,ProductName\n1,Tea\n1,Cake\n2,Tea\n2,Cake\n3,Tea\n4,Coffee\n"),
    (fmt.ROWS, "Tea,Cake\nTea,Cake\nTea\nCoffee\n"),
    (fmt.WIDE, "OrderID,Item1,Item2\n1,Tea,Cake\n2,Tea,Cake\n3,Tea,\n4,Coffee,\n"),
    (fmt.LIST, "OrderID,Products\n1,Tea|Cake\n2,Tea|Cake\n3,Tea\n4,Coffee\n"),
    (fmt.FLAGS, "OrderID,Tea,Cake,Coffee\n1,1,1,0\n2,1,1,0\n3,1,0,0\n4,0,0,1\n"),
]


def workspace():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=45).run()
    return app.button(key="landing_launch_hero").click().run()


@pytest.mark.parametrize("layout,text", CASES)
@pytest.mark.parametrize("excel", [False, True])
def test_equivalent_uploads(layout, text, excel):
    if excel and layout == fmt.ROWS:
        # Headerless input is CSV only. Exercise a worksheet without explicit IDs instead.
        layout, text = fmt.WIDE, "Item 1,Item 2\nTea,Cake\nTea,Cake\nTea,\nCoffee,\n"
    upload = ("orders.csv", text.encode(), "text/csv")
    if excel:
        book = Workbook()
        for row in csv.reader(StringIO(text)):
            book.active.append(row)
        stream = BytesIO()
        book.save(stream)
        upload = ("orders.xlsx", stream.getvalue(), exports.XLSX_MIME)
    app = workspace()
    app.file_uploader[0].set_value(upload).run()
    assert not app.exception and not app.error
    assert any(layout in c.value for c in app.caption)
    bundle = app.session_state["basketiq_prepared"][1]
    assert bundle.matrix.shape == (4, 3)
    assert bundle.matrix.sum().to_dict() == {"Tea": 3, "Cake": 2, "Coffee": 1}
    app.radio(key="navigation").set_value("Frequent Itemsets").run()
    next(b for b in app.button if b.label == "Run Analysis").click().run()
    result = app.session_state["basketiq_mining_result"]
    assert len(result.itemsets) == 4 and len(result.rules) == 2
    assert set(result.rules.support) == {0.5}
    assert set(result.rules.confidence) == {1, 2 / 3}
    assert result.rules.lift.tolist() == pytest.approx([4 / 3] * 2)
    report = insights.generate_insights(bundle.eda, result)
    assert report.recommendations
    assert b"Cake" in exports.csv_bytes(exports.RULES, result.rules)
    book = load_workbook(BytesIO(exports.workbook_bytes(bundle, result, report.recommendations)), read_only=True)
    assert len(list(book["Cleaned Transactions"].values)) == 7
    book.close()
    assert reporting.generate_pdf_report(bundle, result).startswith(b"%PDF")
    for page in ("Exploratory Data Analysis", "Association Rules", "Business Insights"):
        app.radio(key="navigation").set_value(page).run()
        assert not app.exception and app.get("plotly_chart")


@pytest.mark.parametrize("padded", [True, False])
def test_optimisation_shape(padded):
    rows = [["Tea", "Cake", "Milk"][:1 + i % 3] for i in range(7501)]
    rows[0] = ["first", "Tea", "Milk"]
    rows[-1] = ["last"]
    text = "\n".join(",".join(row + [""] * (20 - len(row)) if padded else row) for row in rows)
    raw, layout = fmt.read_csv_layout(text.encode(), "utf-8-sig")
    assert layout == fmt.ROWS
    assert raw.groupby("transaction_id", sort=False).product.agg(list).tolist() == rows


@pytest.mark.parametrize("bad", [b"id,item\n1,A,B\n2,A\n", b'X,Y\n1,"broken', b"id,id\n1,X", b"id,item\n", b"X,Y\n1,\x00"])
def test_invalid_table_never_falls_back_to_baskets(bad):
    with pytest.raises(DatasetError):
        fmt.read_csv_layout(bad, "utf-8-sig")


def test_manual_rows_and_quoted_fields():
    raw, _ = fmt.read_csv_layout(b'"Tea, green",Cake\nMilk,Coffee', "utf-8-sig", fmt.ROWS)
    assert raw["product"].tolist() == ["Tea, green", "Cake", "Milk", "Coffee"]
    assert raw.transaction_id.tolist() == ["1", "1", "2", "2"]


def test_list_ids_and_safe_exports():
    raw, layout = fmt.read_csv_layout('Receipt,Items\n001,"Café;=SUM(A1)"'.encode("utf-16"), "utf-16")
    pairs = fmt.expand(raw, layout, "Receipt", ["Items"], ";")
    assert pairs.transaction_id.tolist() == ["001", "001"]
    assert pairs["product"].tolist() == ["Café", "=SUM(A1)"]
    assert b"'=SUM" in exports.csv_bytes(exports.CLEAN, pairs)


@pytest.mark.parametrize("flags", ["1,2", "0,0", "1,", "true,unknown"])
def test_invalid_or_empty_indicator_rows(flags):
    raw, _ = fmt.read_csv_layout(f"Tea,Cake\n{flags}".encode(), "utf-8-sig", fmt.FLAGS)
    with pytest.raises(DatasetError):
        fmt.expand(raw, fmt.FLAGS, None, ["Tea", "Cake"])


def test_bounded_expansion(monkeypatch):
    monkeypatch.setattr(fmt, "MAX_PAIRS", 2)
    with pytest.raises(DatasetError, match="Too many"):
        fmt.read_csv_layout(b"A,B,C", "utf-8-sig", fmt.ROWS)


def test_manual_format_recovery():
    app = workspace()
    app.file_uploader[0].set_value(("example.csv", b"Tea,Cake\nCoffee,Jam", "text/csv")).run()
    assert "basketiq_prepared" not in app.session_state
    mode = next(r for r in app.radio if r.label == "Dataset format")
    mode.set_value(fmt.ROWS).run()
    assert app.session_state["basketiq_prepared"][1].matrix.shape == (2, 4)
    next(r for r in app.radio if r.label == "Dataset format").set_value(fmt.PAIRS).run()
    assert "basketiq_prepared" not in app.session_state


def test_headerless_pipe_lists_keep_first_basket():
    raw, layout = fmt.read_csv_layout(b"A|B\nC|D\n", "utf-8-sig")
    assert layout == fmt.ROWS
    assert raw.to_dict("list") == {"transaction_id": ["1", "1", "2", "2"], "product": list("ABCD")}


@pytest.mark.parametrize("delimiter", [",", ";", "|", "\t"])
def test_automatic_delimiters_preserve_headerless_rows(delimiter):
    text = delimiter.join(["Tea", "Cake"]) + "\n" + delimiter.join(["Tea", "Coffee"]) + "\n" + "Milk\n"
    raw, layout = fmt.read_csv_layout(text.encode(), "Automatic", row_separator="Automatic")
    assert layout == fmt.ROWS
    assert raw.groupby("transaction_id", sort=False).product.agg(list).tolist() == [["Tea", "Cake"], ["Tea", "Coffee"], ["Milk"]]


def test_ambiguous_wide_metadata_requires_review():
    app = workspace()
    app.file_uploader[0].set_value(("orders.csv", b"ID,Item1,Item2,Region\n001,Tea,Cake,North\n", "text/csv")).run()
    assert "basketiq_prepared" not in app.session_state
    next(c for c in app.checkbox if c.label == "Confirm basket format and columns").check().run()
    bundle = app.session_state["basketiq_prepared"][1]
    assert bundle.matrix.columns.tolist() == ["Cake", "Tea"]
    assert bundle.matrix.index.tolist() == ["001"]


def test_one_hot_header_can_also_be_a_product_name():
    raw, layout = fmt.read_csv_layout(b"OrderID,Product,Cake\n001,1,0\n002,1,1\n", "utf-8-sig")
    assert layout == fmt.FLAGS
    pairs = fmt.expand(raw, layout, "OrderID", ["Product", "Cake"])
    assert pairs["product"].tolist() == ["Product", "Product", "Cake"]


def test_loaded_dataset_guidance_uses_active_products_only():
    app = workspace()
    app.radio(key="navigation").set_value("Dataset and Preprocessing").run()
    assert any("Milk" in str(element.value) for element in app.table)
    app.file_uploader[0].set_value(("electronics.csv", b"OrderID,ProductName\n001,Sensor\n001,Router\n002,Sensor\n", "text/csv")).run()
    assert not app.exception
    assert not app.table
    bundle = app.session_state["basketiq_prepared"][1]
    assert set(bundle.cleaned["product"]) == {"Sensor", "Router"}
    assert all("Milk" not in str(element.value) for element in app.caption)
