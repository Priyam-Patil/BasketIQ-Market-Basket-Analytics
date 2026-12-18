"""Generate spreadsheet-friendly CSV bytes without writing session data to disk."""

import csv
import io
import json
import math
import re
from dataclasses import asdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter

from src.analysis import RULE_METRICS

CLEAN = "cleaned-transactions"
SUMMARY = "eda-summary"
PRODUCTS = "product-statistics"
ITEMS = "frequent-itemsets"
RULES = "association-rules"
INSIGHTS = "business-insights"
LABELS = {
    CLEAN: "Cleaned transactions", SUMMARY: "EDA summary", PRODUCTS: "Product statistics",
    ITEMS: "Frequent itemsets", RULES: "Association rules", INSIGHTS: "Business insights",
}

# Text only. A numeric -0.1 must remain a numeric -0.1.
_FORMULA = re.compile(r"^[\s\ufeff\u200b]*[=+@\-＝＋＠－]|^[\t\r\n]")


def _cell(value):
    if isinstance(value, str) and _FORMULA.match(value):
        return "'" + value
    if isinstance(value, float):
        if math.isnan(value):
            return None
        if math.isinf(value):
            return "Infinity" if value > 0 else "-Infinity"
    return value


def _names(items):
    return json.dumps(sorted(items), ensure_ascii=False)


def _records(kind, data):
    """Yield fixed headers followed by complete records for the supplied selection."""
    if kind in (CLEAN, PRODUCTS):
        columns = (["transaction_id", "product"] if kind == CLEAN else
                   ["rank", "product", "transaction_count", "penetration_pct"])
        yield columns
        yield from data[columns].itertuples(index=False, name=None)
    elif kind == SUMMARY:
        summary = {"dataset": data.filename, "source_columns": len(data.original_columns),
                   **asdict(data.report), **asdict(data.eda.metrics)}
        summary["warnings"] = json.dumps(summary["warnings"], ensure_ascii=False)
        yield summary.keys()
        yield summary.values()
    elif kind == ITEMS:
        yield ("products", "length", "occurrence_count", "support")
        for row in data.itertuples():
            yield _names(row.itemsets), row.length, row.occurrence_count, row.support
    elif kind == RULES:
        fields = ["antecedents", "consequents", *RULE_METRICS,
                  "antecedent_length", "consequent_length", "length"]
        yield [name.replace(" ", "_") for name in fields]
        for left, right, *values in data[fields].itertuples(index=False, name=None):
            yield _names(left), _names(right), *values
    elif kind == INSIGHTS:
        yield ("type", "category", "products", "itemset_size", "antecedents", "consequents",
               "occurrence_count", "support", "confidence", "lift", "consequent_support",
               "explanation", "suggested_action")
        for row in data:
            yield ("recommendation" if row.action else "observation", row.category,
                   _names(row.products), len(row.products) or None,
                   _names(row.antecedents), _names(row.consequents), row.occurrence_count,
                   row.support, row.confidence, row.lift, row.baseline, row.explanation, row.action)
    else:
        raise ValueError("Unknown CSV type.")


def csv_bytes(kind, data):
    """Stream rows to an in-memory UTF-8 buffer. Empty selections retain headers."""
    buffer = io.BytesIO()
    with io.TextIOWrapper(buffer, encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
        for record in _records(kind, data):
            writer.writerow(map(_cell, record))
        stream.flush()
        return buffer.getvalue()


XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def workbook_template():
    """Provide an empty worksheet with recognized transaction headers."""
    workbook = Workbook()
    workbook.active.title = "Transactions"
    workbook.active.append(["transaction_id", "product"])
    return _save_workbook(workbook)


def _save_workbook(workbook):
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def workbook_bytes(bundle, result=None, insight_rows=()):
    """Build a styled complete analysis workbook entirely in memory."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    datasets = [
        ("Summary", SUMMARY, bundle),
        ("Cleaned Transactions", CLEAN, bundle.cleaned),
        ("Product Statistics", PRODUCTS, bundle.eda.product_statistics),
    ]
    if result is not None:
        datasets.extend([("Frequent Itemsets", ITEMS, result.itemsets),
                        ("Association Rules", RULES, result.rules)])
    datasets.append(("Business Insights", INSIGHTS, insight_rows))
    header_fill = PatternFill("solid", fgColor="0F766E")
    header_font = Font(name="Aptos", bold=True, color="FFFFFF", size=10)
    thin = Side(style="thin", color="DCE5EE")
    row_font = Font(name="Aptos", size=10, color="0F172A")
    row_alignment = Alignment(vertical="top", wrap_text=True)
    border = Border(bottom=thin)
    for title, kind, data in datasets:
        sheet = workbook.create_sheet(title=title)
        for record in _records(kind, data):
            sheet.append([_cell(value) for value in record])
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        sheet.row_dimensions[1].height = 28
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.font = row_font
                cell.alignment = row_alignment
                cell.border = border
                if cell.row > 1 and sheet.cell(1, cell.column).value in {
                    "support", "confidence", "antecedent_support", "consequent_support"
                } and isinstance(cell.value, (int, float)):
                    cell.number_format = "0.00%"
        for column in sheet.iter_cols(max_row=min(sheet.max_row, 1000)):
            values = [str(cell.value or "") for cell in column]
            width = min(48, max(12, max((len(value) for value in values), default=12) + 2))
            sheet.column_dimensions[get_column_letter(column[0].column)].width = width
    return _save_workbook(workbook)
