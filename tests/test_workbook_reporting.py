from io import BytesIO
from types import SimpleNamespace

import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook

from src import analysis, data_loader, exports, preprocessing
from src.insights import generate_insights
from src.reporting import generate_pdf_report


def _book(rows):
    workbook = Workbook()
    workbook.active.title = "Instructions"
    data = workbook.create_sheet("Orders")
    for row in rows:
        data.append(row)
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()


def test_excel_worksheet_and_csv_produce_identical_baskets():
    rows = [("Receipt", "Item"), ("001", "Café"), ("001", "Plate"), ("002", "Plate")]
    content = _book(rows)
    assert data_loader.excel_sheet_names(content, "data.xlsx") == ["Instructions", "Orders"]
    excel = data_loader.read_uploaded_excel(content, "data.xlsx", "Orders")
    csv = data_loader.read_uploaded_csv(b"Receipt,Item\n001,Caf\xc3\xa9\n001,Plate\n002,Plate\n")
    pd.testing.assert_frame_equal(excel, csv)
    assert excel.iloc[0, 0] == "001"


@pytest.mark.parametrize("headers", [("Receipt", "Receipt"), ("Receipt", " receipt "), ("Receipt", None, "Item")])
def test_excel_rejects_ambiguous_headers(headers):
    with pytest.raises(data_loader.DatasetError, match="nonempty and unique"):
        data_loader.read_uploaded_excel(_book([headers, ("1", "Plate")]), "data.xlsx", "Orders")


def test_excel_rejects_values_without_headers_instead_of_dropping_them():
    content = _book([("Receipt", "Item"), ("001", "Plate", "Undeclared product")])
    with pytest.raises(data_loader.DatasetError, match="values beyond its headers"):
        data_loader.read_uploaded_excel(content, "data.xlsx", "Orders")


def test_excel_rejects_missing_worksheet_and_invalid_files(monkeypatch):
    content = _book([("transaction_id", "product"), ("001", "Plate")])
    with pytest.raises(data_loader.DatasetError, match="worksheet"):
        data_loader.read_uploaded_excel(content, "data.xlsx", "Missing")
    with pytest.raises(data_loader.DatasetError, match="damaged"):
        data_loader.excel_sheet_names(b"PK\x03\x04corrupted", "data.xlsx")
    with pytest.raises(data_loader.DatasetError, match="xlsx"):
        data_loader.excel_sheet_names(content, "data.xls")
    with pytest.raises(data_loader.DatasetError, match="empty"):
        data_loader.excel_sheet_names(b"", "data.xlsx")
    monkeypatch.setattr(data_loader, "MAX_UPLOAD_BYTES", 10)
    with pytest.raises(data_loader.DatasetError, match="40 MB"):
        data_loader.excel_sheet_names(content, "data.xlsx")


def test_workbook_and_pdf_include_applied_results():
    raw = pd.DataFrame({"transaction_id": ["001", "001", "002", "002", "003"],
                        "product": ["@Cafe", "Plate", "@Cafe", "Plate", "Cup"]})
    cleaned, report = preprocessing.clean_dataset(raw)
    eda = analysis.analyze_dataset(cleaned)
    bundle = SimpleNamespace(filename="A & B.xlsx", original_columns=list(raw.columns),
                             cleaned=cleaned, report=report, eda=eda)
    result = analysis.run_association_analysis(preprocessing.encode_transactions(eda.baskets))
    insights = generate_insights(eda, result)
    payload = exports.workbook_bytes(bundle, result, insights.observations + insights.recommendations)
    workbook = load_workbook(BytesIO(payload))
    assert workbook.sheetnames == ["Summary", "Cleaned Transactions", "Product Statistics",
                                   "Frequent Itemsets", "Association Rules", "Business Insights"]
    assert workbook["Cleaned Transactions"]["A2"].value == "001"
    assert workbook["Cleaned Transactions"]["B2"].value == "'@Cafe"
    assert workbook["Cleaned Transactions"]["B2"].data_type == "s"
    assert workbook["Frequent Itemsets"]["D2"].data_type == "n"
    assert workbook["Frequent Itemsets"]["D2"].number_format == "0.00%"
    pdf = generate_pdf_report(bundle, result)
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")
    assert pdf.count(b"/Type /Page") >= 3

