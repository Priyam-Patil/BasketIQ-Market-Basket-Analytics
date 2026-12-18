"""Parse the bytes as an independent CSV consumer would."""

import csv
import io
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from src import exports as ex
from src.analysis import analyze_dataset, run_association_analysis
from src.insights import generate_insights
from src.preprocessing import clean_dataset, encode_transactions


def parsed(kind, data):
    payload = ex.csv_bytes(kind, data)
    assert payload.startswith(b"\xef\xbb\xbf")
    return list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True))


@pytest.mark.parametrize("label", ["=1+1", "+SUM(1,2)", "-3+2", "@cmd", " \t=cmd", "\rtest",
                                   "\n=1", "\ttext", "\ufeff +1", "＝1", "　＠example"])
def test_formula_like_text_is_escaped_without_mutation(label):
    frame = pd.DataFrame({"transaction_id": [label], "product": [label]})
    assert parsed(ex.CLEAN, frame) == [{"transaction_id": "'" + label, "product": "'" + label}]
    assert frame.iloc[0].tolist() == [label, label]


def test_clean_summary_and_product_precision():
    product = 'Crème, "京" | →\nblue'
    frame = pd.DataFrame({"transaction_id": ["001", "002", "003"], "product": [product, product, "@bad"]})
    cleaned, report = clean_dataset(frame)
    eda = analyze_dataset(cleaned)
    bundle = SimpleNamespace(eda=eda, filename="=bad.csv", original_columns=list(frame), report=report)
    assert parsed(ex.CLEAN, cleaned)[0] == {"transaction_id": "001", "product": product}
    summary, = parsed(ex.SUMMARY, bundle)
    assert summary["dataset"] == "'=bad.csv" and summary["most_frequent_product"] == product
    assert summary["total_transactions"] == "3" and summary["cleaned_rows"] == "3"
    products = parsed(ex.PRODUCTS, eda.product_statistics)
    assert products[0]["product"] == product and products[1]["product"] == "'@bad"
    assert float(products[0]["penetration_pct"]) == pytest.approx(200 / 3)


def test_structured_product_names_and_displayed_subset():
    names = ['USB, "Pro"', "充電 → +", "=A1"]
    frame = pd.DataFrame({"transaction_id": ["1", "1", "2", "2", "3"], "product": names[:2]*2 + names[2:]})
    eda = analyze_dataset(frame)
    result = run_association_analysis(encode_transactions(eda.baskets))
    itemsets = parsed(ex.ITEMS, result.itemsets)
    assert len(itemsets) == 4 and len(parsed(ex.ITEMS, result.itemsets.head(2))) == 2
    pair, = [row for row in itemsets if row["length"] == "2"]
    assert json.loads(pair["products"]) == names[:2]
    rules = parsed(ex.RULES, result.rules)
    assert len(rules) == 2 and len(parsed(ex.RULES, result.rules.head(1))) == 1
    assert rules[0]["conviction"] == "Infinity" and float(rules[0]["support"]) == pytest.approx(2/3)
    assert json.loads(rules[0]["antecedents"]) == names[:1]
    assert json.loads(rules[0]["consequents"]) == names[1:2]
    report = generate_insights(eda, result)
    complete = parsed(ex.INSIGHTS, report.observations + report.recommendations)
    shown = parsed(ex.INSIGHTS, report.recommendations[:1])
    assert len(complete) == len(report.observations) + len(report.recommendations)
    assert len(shown) == 1 and shown[0] in complete
    assert json.loads(shown[0]["products"]) == names[:2]
    assert shown[0]["type"] == "recommendation" and shown[0]["occurrence_count"] == "2"


def test_negative_leverage_is_numeric():
    matrix = pd.DataFrame({"A": [True, True, False], "B": [True, False, True]})
    result = run_association_analysis(matrix, min_lift=0)
    assert float(parsed(ex.RULES, result.rules)[0]["leverage"]) == pytest.approx(-1/9)


def test_empty_files_keep_headers():
    result = run_association_analysis(pd.DataFrame())
    for kind, data in [(ex.ITEMS, result.itemsets), (ex.RULES, result.rules), (ex.INSIGHTS, [])]:
        assert parsed(kind, data) == []
        assert '"support"' in ex.csv_bytes(kind, data).decode("utf-8-sig")
