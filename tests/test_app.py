"""Exercise actual Streamlit uploader widgets and dataset switching."""

from pathlib import Path
from io import BytesIO
import json

import pandas as pd
from openpyxl import Workbook

from streamlit.testing.v1 import AppTest

from src.data_loader import dataset_summary, load_sample_dataset


APP = str(Path(__file__).resolve().parents[1] / "app.py")
STYLES = Path(__file__).resolve().parents[1] / "assets" / "styles.css"


def test_motion_styles_are_stationary_and_respect_reduced_motion():
    css = STYLES.read_text(encoding="utf-8").lower()
    assert "scale(" not in css
    assert "zoom:" not in css
    assert "transform: none !important" in css
    assert "prefers-reduced-motion: reduce" in css
    assert "@keyframes biq-content-enter" in css
    animation = css.split("@keyframes biq-content-enter", 1)[1].split("}", 2)[1]
    assert "opacity" in animation
    assert "transform" not in animation and "scale" not in animation


def upload_app():
    app = app_in_workspace()
    app.radio(key="navigation").set_value("Dataset and Preprocessing").run()
    return app


def app_in_workspace():
    app = AppTest.from_file(APP).run(timeout=30)
    app.button(key="landing_launch_hero").click().run(timeout=30)
    return app


def select_page(app, page):
    app.radio(key="navigation").set_value(page).run()
    return app


def confirm_mapping_if_needed(app):
    candidates = [item for item in app.checkbox if str(getattr(item, "key", "")).startswith("confirm_mapping_")]
    if candidates and not candidates[0].value:
        candidates[0].check().run()
    return app


def test_initial_welcome_does_not_load_sample(monkeypatch):
    from src import data_loader
    def forbidden():
        raise AssertionError("The sample must load only when requested")
    monkeypatch.setattr(data_loader, "load_sample_dataset", forbidden)
    app = AppTest.from_file(APP).run(timeout=30)
    assert not app.exception and not app.metric and not app.get("plotly_chart")
    assert "basketiq_prepared" not in app.session_state
    assert any("Discover product relationships." in html.value and "Drive smarter retail decisions." in html.value and "Discover Patterns. Unlock Insights." in html.value for html in app.html)
    assert not app.file_uploader and app.button(key="landing_launch_hero").label == "Upload Dataset"
    assert app.button(key="landing_explore_sample").label == "Explore Sample Dataset"
    app.button(key="landing_launch_hero").click().run()
    assert sum("Understand what shoppers buy together" in html.value for html in app.html) == 1
    assert len(app.file_uploader) == 1
    uploader = app.file_uploader[0]
    assert uploader.label == "Upload Dataset"
    assert set(uploader.proto.type) == {".csv", ".xlsx"}
    assert app.button(key="explore_sample").label == "Explore Sample Dataset"
    for page in ("Dataset and Preprocessing", "Exploratory Data Analysis", "Frequent Itemsets",
                 "Association Rules", "Business Insights"):
        select_page(app, page)
        assert not app.exception and not app.metric and not app.get("plotly_chart")
        assert len(app.file_uploader) == 1


def test_landing_navigation_preserves_workspace_dataset_and_page():
    app = app_in_workspace()
    app.button(key="explore_sample").click().run(timeout=30)
    prepared = app.session_state["basketiq_prepared"][1]
    select_page(app, "Association Rules")
    app.button(key="workspace_home").click().run()
    assert app.session_state["basketiq_view"] == "landing"
    assert app.session_state["basketiq_prepared"][1] is prepared
    app.button(key="landing_launch_nav").click().run()
    assert app.radio(key="navigation").value == "Association Rules"
    assert app.session_state["basketiq_prepared"][1] is prepared


def test_landing_feature_navigation_updates_existing_sidebar_selection():
    app = app_in_workspace()
    app.button(key="workspace_home").click().run(timeout=30)
    assert app.session_state["basketiq_view"] == "landing"
    assert app.session_state["basketiq_navigation"] == "Overview"
    app.button(key="landing_feature_open_eda").click().run(timeout=30)
    assert not app.exception
    assert app.session_state["basketiq_view"] == "workspace"
    assert app.radio(key="navigation").value == "Exploratory Data Analysis"


def test_landing_assets_are_responsive_theme_aware_and_reduce_motion_ready():
    from src.landing import render_landing
    css = STYLES.read_text(encoding="utf-8")
    app = AppTest.from_file(APP).run(timeout=30)
    landing_markup = " ".join(html.value for html in app.html)
    for section in ("#home", "#features", "#how-it-works", "Dataset detection and validation", "Support, confidence, and lift", "CSV, Excel, and PDF reports"):
        assert section in landing_markup
    assert "@media(max-width:760px)" in css
    assert "@media(prefers-reduced-motion:reduce)" in css
    assert "body:has(.biq-landing)" in landing_markup
    assert ".biq-hero-copy" in css and "text-align:center" in css
    assert ".st-key-landing_hero_actions" in css


def test_landing_feature_actions_open_their_real_workspace_sections():
    app = AppTest.from_file(APP).run(timeout=30)
    feature_routes = {
        "landing_feature_open_detect": "Dataset and Preprocessing",
        "landing_feature_open_clean": "Dataset and Preprocessing",
        "landing_feature_open_eda": "Exploratory Data Analysis",
        "landing_feature_open_itemsets": "Frequent Itemsets",
        "landing_feature_open_rules": "Association Rules",
        "landing_feature_open_metrics": "Association Rules",
        "landing_feature_open_relationships": "Association Rules",
        "landing_feature_open_crosssell": "Business Insights",
        "landing_feature_open_bundles": "Business Insights",
        "landing_feature_open_placement": "Business Insights",
        "landing_feature_open_recommendations": "Business Insights",
        "landing_feature_open_reports": "Business Insights",
    }
    for key, page in feature_routes.items():
        app = AppTest.from_file(APP).run(timeout=30)
        assert app.button(key=key), f"Missing real workspace action: {key}"
        app.button(key=key).click().run(timeout=30)
        assert not app.exception
        assert app.session_state["basketiq_view"] == "workspace"
        assert app.radio(key="navigation").value == page
        assert app.session_state.get("basketiq_prepared") is None


def test_landing_sample_action_loads_only_when_requested():
    app = AppTest.from_file(APP).run(timeout=30)
    assert app.session_state.get("basketiq_prepared") is None
    app.button(key="landing_explore_sample").click().run(timeout=30)
    assert not app.exception
    assert app.session_state["basketiq_view"] == "workspace"
    assert app.radio(key="navigation").value == "Overview"
    assert app.session_state.get("dataset_source") == "sample"
    assert app.session_state["basketiq_prepared"][1].filename == "groceries.csv"


def test_breadbasket_upload_autodetects_transaction_item_and_prepares():
    app = upload_app()
    content = (
        "Transaction,Item,Date,Time,Price,Quantity\n"
        "001,Bread,2026-01-01,09:00,2.50,1\n"
        "001,Tea,2026-01-01,09:00,3.00,1\n"
        "002,Bread,2026-01-02,11:30,2.50,2\n"
    ).encode()
    app.file_uploader[0].set_value(("BreadBasket_DMS.csv", content, "text/csv")).run()
    assert not app.exception and not app.error and app.session_state.get("basketiq_prepared")
    assert next(item for item in app.selectbox if item.label == "Transaction identifier column").value == "Transaction"
    assert next(item for item in app.selectbox if item.label == "Product / item column").value == "Item"
    bundle = app.session_state["basketiq_prepared"][1]
    assert list(bundle.matrix.columns) == ["Bread", "Tea"]
    assert "Date" not in bundle.matrix.columns
    assert bundle.eda.metrics.total_transactions == 2
    assert bundle.eda.metrics.transaction_product_records == 3
    assert dict(zip(bundle.eda.product_statistics["product"], bundle.eda.product_statistics["transaction_count"])) == {"Bread": 2, "Tea": 1}
    select_page(app, "Frequent Itemsets")
    run_mining(app)
    itemsets = app.session_state["basketiq_mining_result"].itemsets
    supports = {frozenset(row.itemsets): row.support for row in itemsets.itertuples()}
    assert supports[frozenset({"Bread"})] == 1.0
    assert supports[frozenset({"Tea"})] == 0.5
    assert supports[frozenset({"Bread", "Tea"})] == 0.5
    rules = app.session_state["basketiq_mining_result"].rules
    bread_to_tea = rules[(rules.antecedents == frozenset({"Bread"})) & (rules.consequents == frozenset({"Tea"}))].iloc[0]
    assert bread_to_tea.confidence == 0.5 and bread_to_tea.lift == 1.0


def test_ambiguous_mapping_needs_confirmation_and_never_shows_ready():
    app = upload_app()
    app.file_uploader[0].set_value(("orders.csv", b"Field A,Field B\n01,Cable\n01,Adapter\n02,Cable\n", "text/csv")).run()
    assert not app.exception and not app.session_state.get("basketiq_prepared")
    assert app.info and "Dataset Settings" in " ".join(item.label for item in app.get("expander"))
    assert not any("Ready" in html.value for html in app.html)
    next(item for item in app.selectbox if item.label == "Transaction identifier column").select("Field A").run()
    next(item for item in app.selectbox if item.label == "Product / item column").select("Field B").run()
    assert not app.session_state.get("basketiq_prepared")
    confirm_mapping_if_needed(app)
    assert not app.exception and app.session_state.get("basketiq_prepared")
    assert list(app.session_state["basketiq_prepared"][1].cleaned.columns) == ["transaction_id", "product"]


def test_welcome_upload_removal_and_sample_replacement():
    app = app_in_workspace()
    app.file_uploader[0].set_value(("orders.csv", b"transaction_id,product\n001,Tea\n001,Bread\n002,Tea\n", "text/csv")).run(timeout=30)
    assert not app.exception and {m.label: m.value for m in app.metric}["Transactions"] == "2"
    select_page(app, "Frequent Itemsets")
    run_mining(app)
    assert app.session_state["basketiq_mining_result"] is not None
    app.button(key="remove_dataset").click().run()
    assert "basketiq_mining_result" not in app.session_state
    assert "basketiq_prepared" not in app.session_state and not app.metric
    select_page(app, "Overview")
    assert "Understand what shoppers buy together" in " ".join(h.value for h in app.html)
    app.button(key="explore_sample").click().run(timeout=30)
    assert {m.label: m.value for m in app.metric}["Transactions"] == "9,835"
    assert "basketiq_mining_result" not in app.session_state
    app.file_uploader[0].set_value(("replacement.csv", b"transaction_id,product\n010,Cable\n", "text/csv")).run(timeout=30)
    assert {m.label: m.value for m in app.metric}["Transactions"] == "1"
    assert app.session_state["basketiq_prepared"][1].cleaned.iloc[0]["product"] == "Cable"


def test_equivalent_excel_and_csv_analysis_and_worksheet_invalidation():
    app = upload_app()
    csv = "transaction_id,product\n001,Café\n001,Plate\n002,Café\n003,Cup\n"
    app.file_uploader[0].set_value(("orders.csv", csv.encode(), "text/csv")).run()
    select_page(app, "Frequent Itemsets")
    run_mining(app)
    previous = app.session_state["basketiq_mining_result"]
    previous_matrix = app.session_state["basketiq_prepared"][1].matrix.copy()
    workbook=Workbook()
    workbook.active.title="Orders"
    for row in csv.strip().splitlines():
        workbook.active.append(row.split(","))
    other=workbook.create_sheet("Other")
    other.append(["transaction_id","product"])
    other.append(["009","Desk Lamp"])
    stream=BytesIO()
    workbook.save(stream)
    app.file_uploader[0].set_value(("orders.xlsx", stream.getvalue(),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")).run()
    assert not app.error and not app.exception
    assert "basketiq_mining_result" not in app.session_state
    assert next(s for s in app.selectbox if s.label=="Worksheet").value=="Orders"
    pd.testing.assert_frame_equal(app.session_state["basketiq_prepared"][1].matrix, previous_matrix)
    run_mining(app)
    result=app.session_state["basketiq_mining_result"]
    pd.testing.assert_frame_equal(result.itemsets, previous.itemsets)
    pd.testing.assert_frame_equal(result.rules, previous.rules)
    next(s for s in app.selectbox if s.label=="Worksheet").select("Other").run()
    assert "basketiq_mining_result" not in app.session_state
    assert list(app.session_state["basketiq_prepared"][1].matrix.columns)==["Desk Lamp"]


def test_excel_worksheet_is_parsed_once_across_navigation_and_format_changes(monkeypatch):
    from src import data_loader

    workbook = Workbook()
    workbook.active.title = "Orders"
    workbook.active.append(["OrderID", "ProductName"])
    workbook.active.append(["001", "Tea"])
    workbook.active.append(["001", "Cake"])
    second = workbook.create_sheet("Other")
    second.append(["OrderID", "ProductName"])
    second.append(["002", "Lamp"])
    stream = BytesIO()
    workbook.save(stream)

    real_reader = data_loader.read_uploaded_excel
    sheets_read = []

    def counted_reader(*args, **kwargs):
        sheets_read.append(kwargs.get("sheet_name"))
        return real_reader(*args, **kwargs)

    monkeypatch.setattr(data_loader, "read_uploaded_excel", counted_reader)
    app = upload_app()
    app.file_uploader[0].set_value(("orders.xlsx", stream.getvalue(),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")).run()
    assert sheets_read == ["Orders"]
    original = app.session_state["basketiq_prepared"][1]
    for page in ("Overview", "Exploratory Data Analysis", "Frequent Itemsets",
                 "Association Rules", "Business Insights", "Dataset and Preprocessing"):
        select_page(app, page)
        assert not app.exception
        assert app.session_state["basketiq_prepared"][1] is original
    assert sheets_read == ["Orders"]
    next(widget for widget in app.radio if widget.label == "Dataset format").set_value(
        "Transaction and product").run()
    assert sheets_read == ["Orders"]
    next(widget for widget in app.selectbox if widget.label == "Worksheet").select("Other").run()
    assert sheets_read == ["Orders", "Other"]
    assert app.session_state["basketiq_prepared"][1].eda.metrics.most_frequent_product == "Lamp"
    app.button(key="remove_dataset").click().run()
    assert "basketiq_excel_raw" not in app.session_state


def test_every_rendered_chart_disables_application_zoom():
    app = mining_app()
    run_mining(app)
    for page in ("Overview", "Exploratory Data Analysis", "Frequent Itemsets", "Association Rules", "Business Insights"):
        select_page(app, page)
        assert not app.exception
        for chart in app.get("plotly_chart"):
            layout = json.loads(chart.proto.spec)["layout"]
            config = json.loads(chart.proto.config)
            assert layout["dragmode"] is False
            assert layout["xaxis"]["fixedrange"] and layout["yaxis"]["fixedrange"]
            assert config["scrollZoom"] is False and config["doubleClick"] is False
            assert {"zoom2d", "zoomIn2d", "zoomOut2d", "pan2d"} <= set(config["modeBarButtonsToRemove"])


def test_theme_preserves_dataset_and_changes_chart_surface():
    app = app_in_workspace()
    app.button(key="explore_sample").click().run(timeout=30)
    prepared = app.session_state["basketiq_prepared"][1]
    app.button(key="basketiq_theme_toggle").click().run()
    assert not app.exception
    assert app.session_state["basketiq_theme"] == "dark"
    assert app.session_state["basketiq_prepared"][1] is prepared
    assert json.loads(app.get("plotly_chart")[0].proto.spec)["layout"]["paper_bgcolor"] == "#1E293B"
    select_page(app, "Exploratory Data Analysis")
    assert app.session_state["basketiq_theme"] == "dark"
    app.button(key="basketiq_theme_toggle").click().run()
    assert not app.exception
    assert app.session_state["basketiq_theme"] == "light"
    assert app.session_state["basketiq_prepared"][1] is prepared


def test_sample_render_and_switch_to_empty_upload():
    app = app_in_workspace()
    app.button(key="explore_sample").click().run(timeout=30)
    stats = dataset_summary(load_sample_dataset())
    assert not app.exception
    assert app.radio(key="navigation").value == "Overview"
    assert {metric.label: metric.value for metric in app.metric}["Transactions"] == f'{stats["transactions"]:,}'
    assert len(app.get("plotly_chart")) == 3
    assert not app.dataframe
    select_page(app, "Dataset and Preprocessing")
    assert any(frame.value.shape == (20, 20) for frame in app.dataframe)
    assert len(app.get("download_button")) >= 2
    app.button(key="remove_dataset").click().run()
    assert not app.exception and not app.dataframe and not app.metric
    assert app.info


def test_canonical_upload_replacement_clear_and_switch():
    app = upload_app()
    app.file_uploader[0].set_value(("orders.csv", b"transaction_id,product\n001,Milk\n001,Bread\n", "text/csv")).run()
    assert not app.exception and not app.error
    assert app.dataframe[0].value["transaction_id"].tolist() == ["001", "001"]
    assert [metric.value for metric in app.metric[:4]] == ["2", "2", "1", "2"]
    app.file_uploader[0].set_value(("new.csv", b"basket,goods\n9,Tea\n", "text/csv")).run()
    assert app.dataframe and not app.warning
    assert app.dataframe[0].value.to_dict("list") == {"transaction_id": ["9"], "product": ["Tea"]}
    next(box for box in app.selectbox if box.label == "Transaction identifier column").select("basket").run()
    next(box for box in app.selectbox if box.label == "Product / item column").select("goods").run()
    assert app.dataframe[0].value["product"].tolist() == ["Tea"]
    assert app.dataframe[2].value["product"].tolist() == ["Tea"]
    assert app.dataframe[3].value.shape == (1, 1)
    assert list(app.dataframe[3].value.columns) == ["Tea"]
    app.file_uploader[0].clear().run()
    assert not app.dataframe and not app.metric
    app.button(key="explore_sample").click().run(timeout=30)
    assert app.success and len(app.dataframe[0].value) == 100
    assert not app.exception


def test_manual_mapping_invalid_mapping_then_recovery():
    app = upload_app()
    app.file_uploader[0].set_value(("custom.csv", b"reference,goods,cost\n001,Tea,3\n001,Cake,4\n", "text/csv")).run()
    assert app.info and not app.dataframe
    next(box for box in app.selectbox if box.label == "Transaction identifier column").select("reference").run()
    next(box for box in app.selectbox if box.label == "Product / item column").select("reference").run()
    assert "must be different" in app.error[0].value
    assert not app.dataframe
    next(box for box in app.selectbox if box.label == "Product / item column").select("goods").run()
    next(item for item in app.checkbox if "confirm_mapping_" in item.key).check().run()
    assert not app.exception and not app.error
    assert [metric.value for metric in app.metric[:4]] == ["2", "3", "1", "2"]
    assert list(app.dataframe[0].value.columns) == ["transaction_id", "product"]


def test_invalid_upload_clears_results_and_encoding_can_recover():
    app = upload_app()
    app.file_uploader[0].set_value(("valid.csv", b"transaction_id,product\n1,Tea\n", "text/csv")).run()
    assert app.dataframe
    app.file_uploader[0].set_value(("broken.csv", b'transaction_id,product\n1,"Tea', "text/csv")).run()
    assert app.error and not app.dataframe and not app.metric and not app.exception
    app.file_uploader[0].set_value(("empty.csv", b"", "text/csv")).run()
    assert "empty" in app.error[0].value and not app.dataframe
    app.file_uploader[0].set_value(("windows.csv", b"transaction_id,product\n1,Caf\xe9\n", "text/csv")).run()
    assert not app.error and not app.exception
    assert not app.error and not app.exception
    assert app.dataframe[0].value["product"].tolist() == ["Café"]
    # A new upload must not inherit Windows-1252 and corrupt valid UTF-8 text.
    app.file_uploader[0].set_value(("utf8.csv", "transaction_id,product\n001,Café\n".encode("utf-8"), "text/csv")).run()
    assert next(box for box in app.selectbox if box.label == "CSV encoding").value == "Automatic"
    assert not app.error and not app.exception
    assert app.dataframe[0].value["product"].tolist() == ["Café"]


def test_sales_records_without_basket_identifier_require_manual_mapping():
    app = upload_app()
    payload = (b"User_ID,Gender,Product_ID,Product_Category,Amount\n"
               b"1001,F,P01,Auto,150\n1002,M,P02,Food,200\n"
               b"1001,F,P03,Auto,175\n")
    app.file_uploader[0].set_value(("sales.csv", payload, "text/csv")).run()
    assert not app.exception and not app.error
    assert "basketiq_prepared" not in app.session_state
    assert next(box for box in app.selectbox if box.label == "Transaction identifier column").value is None
    assert next(box for box in app.selectbox if box.label == "Product / item column").value == "Product_ID"


def test_replacing_dataset_on_overview_keeps_uploader_in_sidebar():
    app = app_in_workspace()
    app.file_uploader[0].set_value(("first.csv", b"OrderID,ProductName\n1,Tea\n", "text/csv")).run()
    assert app.session_state["basketiq_uploader_in_sidebar"]
    assert app.session_state["basketiq_prepared"][1].eda.metrics.most_frequent_product == "Tea"
    app.file_uploader[0].set_value(("second.csv", b"OrderID,ProductName\n2,Cake\n", "text/csv")).run()
    assert app.session_state["basketiq_uploader_in_sidebar"]
    assert app.session_state["basketiq_prepared"][1].eda.metrics.most_frequent_product == "Cake"
    app.button(key="remove_dataset").click().run()
    assert not app.session_state["basketiq_uploader_in_sidebar"]
    assert "basketiq_prepared" not in app.session_state


def test_blank_cell_warning_retains_rows():
    app = upload_app()
    app.file_uploader[0].set_value(("blanks.csv", b"transaction_id,product\n1,Tea\n,\n", "text/csv")).run()
    assert app.warning and not app.exception
    assert len(app.dataframe[0].value) == 2
    assert len(app.dataframe[2].value) == 1
    assert app.dataframe[3].value.shape == (1, 1)


def test_automatic_cleaning_report_previews_and_export():
    app = upload_app()
    content = b"transaction_id,product\n001, Tea \n001,Tea\n001,Bread\n002,Tea\n,Tea\n003,\n"
    app.file_uploader[0].set_value(("messy.csv", content, "text/csv")).run()
    assert not app.exception and not app.error
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Raw rows"] == "6"
    assert metrics["Cleaned rows"] == "3"
    assert metrics["Invalid records removed"] == "2"
    assert metrics["Duplicate pairs removed"] == "1"
    assert metrics["Total rows removed"] == "3"
    assert app.dataframe[1].value.loc[0, "Raw"] == 6
    assert app.dataframe[1].value.loc[0, "Cleaned"] == 3
    assert app.dataframe[2].value["product"].tolist() == ["Tea", "Bread", "Tea"]
    matrix = app.dataframe[3].value
    assert list(matrix.index) == ["001", "002"]
    assert list(matrix.columns) == ["Bread", "Tea"]
    assert matrix.to_numpy().tolist() == [[True, True], [False, True]]
    assert any(button.label == "Download Cleaned Dataset" for button in app.get("download_button"))


def test_preprocessing_changes_with_column_mapping():
    app = upload_app()
    app.file_uploader[0].set_value(("mapping.csv", b"receipt,goods,alternative\nA,Tea,Soup\nA,Bread,Soup\n", "text/csv")).run()
    next(box for box in app.selectbox if box.label == "Transaction identifier column").select("receipt").run()
    next(box for box in app.selectbox if box.label == "Product / item column").select("goods").run()
    assert list(app.dataframe[3].value.columns) == ["Bread", "Tea"]
    next(box for box in app.selectbox if box.label == "Product / item column").select("alternative").run()
    confirm_mapping_if_needed(app)
    assert len(app.dataframe[2].value) == 1
    assert list(app.dataframe[3].value.columns) == ["Soup"]
    assert {metric.label: metric.value for metric in app.metric}["Duplicate pairs removed"] == "1"
    next(box for box in app.selectbox if box.label == "Transaction identifier column").select("goods").run()
    assert list(app.dataframe[3].value.index) == ["Bread", "Tea"]
    assert app.dataframe[3].value.shape == (2, 1)
    assert not app.exception


def test_all_invalid_dataset_shows_report_and_clears_processed_results():
    app = upload_app()
    app.file_uploader[0].set_value(("valid.csv", b"transaction_id,product\n001,Tea\n", "text/csv")).run()
    assert len(app.dataframe) == 4
    app.file_uploader[0].set_value(("invalid.csv", b"transaction_id,product\n,Tea\n001,\n", "text/csv")).run()
    assert not app.exception and "No valid records remain" in app.error[0].value
    assert len(app.dataframe) == 2  # Raw preview and raw summary remain.
    assert {metric.label: metric.value for metric in app.metric}["Cleaned rows"] == "0"
    assert not any(button.label == "Download cleaned transaction CSV" for button in app.get("download_button"))


def test_matrix_limit_keeps_cleaned_preview_and_export(monkeypatch):
    from src import preprocessing
    encode = preprocessing.encode_transactions
    monkeypatch.setattr(preprocessing, "encode_transactions", lambda baskets: encode(baskets, max_cells=1))
    app = upload_app()
    app.file_uploader[0].set_value(("large.csv", b"transaction_id,product\nA,Tea\nB,Soup\n", "text/csv")).run()
    assert not app.exception and any("memory safeguard" in warning.value for warning in app.warning)
    assert len(app.dataframe) == 3  # Raw preview, raw summary, and cleaned data.
    assert len(app.dataframe[2].value) == 2
    assert any(button.label == "Download Cleaned Dataset" for button in app.get("download_button"))
    assert not app.get("plotly_chart")
    select_page(app, "Exploratory Data Analysis")
    assert len(app.get("plotly_chart")) == 5
    assert {metric.label: metric.value for metric in app.metric}["Transactions"] == "2"
    assert not any(button.label == "Run Analysis" for button in app.button)


def chart_data(app, index=0):
    return json.loads(app.get("plotly_chart")[index].proto.spec)["data"][0]


def test_eda_metrics_charts_table_and_top_n():
    app = upload_app()
    app.file_uploader[0].set_value(("retail.csv", b"transaction_id,product\n001,Cable\n001,Mouse\nB,Cable\nC,Stand\n", "text/csv")).run()
    select_page(app, "Exploratory Data Analysis")
    assert not app.exception and not app.error
    assert app.radio(key="navigation").value == "Exploratory Data Analysis"
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Transactions"] == "3" and metrics["Unique products"] == "3"
    assert metrics["Product records"] == "4" and metrics["Average basket"] == "1.33"
    assert len(app.get("plotly_chart")) == 5
    assert chart_data(app)["y"] == ["Cable", "Mouse", "Stand"]
    assert chart_data(app)["x"] == [2, 1, 1]
    assert chart_data(app, 3)["values"] == [2, 1]
    assert app.dataframe[-1].value["product"].tolist() == ["Cable", "Mouse", "Stand"]
    app.number_input[0].set_value(1).run()
    assert not app.exception
    assert chart_data(app)["y"] == ["Cable"]
    assert chart_data(app, 1)["y"] == ["Mouse"]
    assert len(app.dataframe[-1].value) == 3  # The table retains all products.
    select_page(app, "Dataset and Preprocessing")
    select_page(app, "Exploratory Data Analysis")
    assert app.number_input[0].value == 1


def test_eda_dataset_replacement_small_input_and_invalid_recovery():
    app = upload_app()
    app.file_uploader[0].set_value(("old.csv", b"transaction_id,product\nA,Shirt\nA,Hat\nB,Shoes\n", "text/csv")).run()
    select_page(app, "Exploratory Data Analysis")
    app.number_input[0].set_value(3).run()
    app.file_uploader[0].set_value(("new.csv", b"transaction_id,product\nR1,Pasta\n", "text/csv")).run()
    assert not app.exception and app.number_input[0].value == 1
    assert app.number_input[0].max == 1
    assert chart_data(app)["y"] == ["Pasta"] and chart_data(app)["x"] == [1]
    assert chart_data(app, 4)["x"] == [100.0]
    assert app.dataframe[-1].value["product"].tolist() == ["Pasta"]
    app.file_uploader[0].set_value(("bad.csv", b"transaction_id,product\n,\n", "text/csv")).run()
    assert app.error and not app.exception and not app.get("plotly_chart") and not app.number_input
    app.button(key="explore_sample").click().run(timeout=30)
    assert not app.exception and len(app.get("plotly_chart")) == 5
    assert "Pasta" not in app.dataframe[-1].value["product"].tolist()


def test_eda_recalculates_after_mapping_changes():
    app = upload_app()
    app.file_uploader[0].set_value(("mapping.csv", b"receipt,goods,other\nA,Shirt,Soup\nA,Hat,Soup\nB,Shirt,Pasta\n", "text/csv")).run()
    next(box for box in app.selectbox if box.label == "Transaction identifier column").select("receipt").run()
    next(box for box in app.selectbox if box.label == "Product / item column").select("goods").run()
    select_page(app, "Exploratory Data Analysis")
    assert chart_data(app)["y"] == ["Shirt", "Hat"]
    select_page(app, "Dataset and Preprocessing")
    next(box for box in app.selectbox if box.label == "Product / item column").select("other").run()
    confirm_mapping_if_needed(app)
    select_page(app, "Exploratory Data Analysis")
    assert not app.exception
    assert chart_data(app)["y"] == ["Pasta", "Soup"]
    assert chart_data(app)["x"] == [1, 1]
    assert {metric.label: metric.value for metric in app.metric}["Product records"] == "2"


def test_top_n_fragment_does_not_reload_or_preprocess_upload(monkeypatch):
    from src import analysis, data_loader, preprocessing
    app = upload_app()
    app.file_uploader[0].set_value(("retail.csv", b"transaction_id,product\nA,Shirt\nA,Hat\nB,Shirt\n", "text/csv")).run()
    select_page(app, "Exploratory Data Analysis")
    def must_not_run(*args, **kwargs):
        raise AssertionError("Top N must not reload, clean, analyze, or encode the dataset")
    monkeypatch.setattr(data_loader, "read_uploaded_csv", must_not_run)
    monkeypatch.setattr(preprocessing, "clean_dataset", must_not_run)
    monkeypatch.setattr(preprocessing, "encode_transactions", must_not_run)
    monkeypatch.setattr(analysis, "analyze_dataset", must_not_run)
    app.number_input[0].set_value(1).run()
    assert not app.exception and chart_data(app)["y"] == ["Shirt"]
    assert len(app.dataframe[-1].value) == 2


def test_private_upload_sessions_keep_separate_eda():
    first = upload_app()
    first.file_uploader[0].set_value(("first.csv", b"transaction_id,product\nA,Shirt\nA,Hat\n", "text/csv")).run()
    select_page(first, "Exploratory Data Analysis")
    second = upload_app()
    second.file_uploader[0].set_value(("second.csv", b"transaction_id,product\nX,Pasta\n", "text/csv")).run()
    select_page(second, "Exploratory Data Analysis")
    assert chart_data(second)["y"] == ["Pasta"]
    first.number_input[0].set_value(1).run()
    assert chart_data(first)["y"] == ["Hat"]
    assert "Pasta" not in first.dataframe[-1].value["product"].tolist()
    assert not first.exception and not second.exception


def input_by_label(app,label):
    return next(widget for widget in app.number_input if widget.label == label)


def run_mining(app):
    return next(button for button in app.button if button.label == "Run Analysis").click().run()


def mining_app():
    app=upload_app()
    app.file_uploader[0].set_value(("electronics.csv",b"transaction_id,product\n001,Cable\n001,Mouse\n001,Stand\n002,Cable\n002,Mouse\n003,Cable\n004,Mouse\n005,Stand\n","text/csv")).run()
    select_page(app, "Frequent Itemsets")
    return app


def test_mining_execution_kpis_tables_charts_and_pending_parameters():
    app=mining_app()
    assert not app.exception and not any(header.value=="Frequent itemsets" for header in app.subheader)
    assert input_by_label(app,"Maximum itemset length").value==3
    run_mining(app)
    assert not app.exception and not app.error
    metrics={metric.label:metric.value for metric in app.metric}
    assert metrics["Total itemsets"]=="7"
    assert metrics["Single products"]=="3" and metrics["Pairs"]=="3" and metrics["Larger sets"]=="1"
    assert len(app.get("plotly_chart"))==2
    assert app.dataframe[-1].value["Products purchased together"].str.contains("Cable").any()
    select_page(app, "Association Rules")
    metrics={metric.label:metric.value for metric in app.metric}
    assert metrics["Discovered rules"]=="8" and len(app.get("plotly_chart"))==4
    assert "Products purchased" in app.dataframe[0].value
    assert "Products also purchased" in app.dataframe[0].value
    friendly_rules = app.dataframe[0].value
    assert list(friendly_rules.columns) == ["Products purchased", "Products also purchased",
                                            "Support (%)", "Confidence (%)", "Lift",
                                            "Transactions together"]
    assert not friendly_rules["Products purchased"].str.contains(r"[{}\[\]]", regex=True).any()
    matrix = app.session_state["basketiq_prepared"][1].matrix
    rule_rows = app.session_state["basketiq_mining_result"].rules
    from src.analysis import display_itemset
    from src.mining_ui import _co_purchase_counts, _rule_table
    expected_counts = _co_purchase_counts(rule_rows, matrix)
    expected_by_direction = {
        (display_itemset(row.antecedents), display_itemset(row.consequents)): count
        for row, count in zip(rule_rows.itertuples(), expected_counts)
    }
    for row in friendly_rules.itertuples(index=False):
        assert row[5] == expected_by_direction[(row[0], row[1])]
    advanced = _rule_table(rule_rows)
    assert "Conviction" in advanced and "Starting products" in advanced
    assert not any("_" in column for column in advanced.columns)
    input_by_label(app,"Minimum support (%)").set_value(90.0).run()
    assert any("pending" in message.value.lower() for message in app.warning)
    assert {metric.label:metric.value for metric in app.metric}["Discovered rules"]=="8"
    select_page(app, "Frequent Itemsets")
    select_page(app, "Association Rules")
    assert input_by_label(app,"Minimum support (%)").value == 90.0
    run_mining(app)
    assert not app.exception
    assert {metric.label:metric.value for metric in app.metric}["Discovered rules"]=="0"


def test_rule_filters_sort_and_top_n_do_not_rerun_mining(monkeypatch):
    from src import mining_ui,analysis
    app=mining_app()
    run_mining(app)
    select_page(app, "Association Rules")
    def forbidden(*args,**kwargs):
        raise AssertionError("Display controls must not rerun mining")
    monkeypatch.setattr(mining_ui,"run_association_analysis",forbidden)
    monkeypatch.setattr(analysis,"apriori",forbidden)
    monkeypatch.setattr(analysis,"association_rules",forbidden)
    next(widget for widget in app.selectbox if widget.label=="Rank rules by").select("Confidence").run()
    next(widget for widget in app.selectbox if widget.label=="Find a product").select("Stand").run()
    input_by_label(app,"Top N rules shown").set_value(2).run()
    assert not app.exception and len(app.dataframe[-1].value)==2
    assert all("Stand" in a+c for a,c in zip(app.dataframe[0].value["Products purchased"],app.dataframe[0].value["Products also purchased"]))
    assert {metric.label:metric.value for metric in app.metric}["Discovered rules"]=="8"


def test_rule_display_filters_reset_without_remining(monkeypatch):
    from src import mining_ui
    app = mining_app()
    run_mining(app)
    select_page(app, "Association Rules")
    result = app.session_state["basketiq_mining_result"]

    def forbidden(*args, **kwargs):
        raise AssertionError("Resetting display filters must not rerun Apriori")

    monkeypatch.setattr(mining_ui, "run_association_analysis", forbidden)
    next(widget for widget in app.selectbox if widget.label == "Rank rules by").select("Confidence").run()
    next(widget for widget in app.selectbox if widget.label == "Find a product").select("Stand").run()
    input_by_label(app, "Top N rules shown").set_value(2).run()
    app.button(key=next(button.key for button in app.button if button.label == "Reset display filters")).click().run()

    assert not app.exception
    assert app.selectbox(key=next(widget.key for widget in app.selectbox if widget.label == "Rank rules by")).value == "Lift"
    assert app.selectbox(key=next(widget.key for widget in app.selectbox if widget.label == "Find a product")).value is None
    assert input_by_label(app, "Top N rules shown").value == min(10, len(result.rules))
    assert app.session_state["basketiq_mining_result"] is result


def test_recommendation_filters_reset_to_defaults():
    app = mining_app()
    run_mining(app)
    select_page(app, "Business Insights")
    result = app.session_state["basketiq_mining_result"]
    app.selectbox(key="insight_rank").select("Lift").run()
    app.selectbox(key="insight_product_Cross-selling").select("Cable").run()
    app.selectbox(key="insight_category").select("Bundles").run()
    app.button(key="insight_reset_filters").click().run()

    assert not app.exception
    assert app.selectbox(key="insight_category").value == "Cross-selling"
    assert app.selectbox(key="insight_rank").value == "Support"
    assert app.selectbox(key="insight_product_Cross-selling").value is None
    assert app.session_state["basketiq_mining_result"] is result
    assert any("Reset recommendation filters" == button.label for button in app.button)


def test_reset_recommendations_respects_small_result_limit():
    app = mining_app()
    run_mining(app)
    select_page(app, "Business Insights")
    assert input_by_label(app, "Top N").max == 2
    input_by_label(app, "Top N").set_value(1).run()
    app.button(key="insight_reset_filters").click().run()
    assert not app.exception
    assert input_by_label(app, "Top N").value == 2


def test_metric_descriptions_and_dataset_size_support_guidance():
    app = mining_app()
    select_page(app, "Overview")
    transaction_metric = next(metric for metric in app.metric if metric.label == "Transactions")
    assert "distinct baskets" in transaction_metric.proto.help.lower()
    select_page(app, "Frequent Itemsets")
    caption = " ".join(item.value for item in app.caption)
    assert "support requires at least" in caption
    assert "of 5 baskets" in caption
    assert all(widget.proto.help for widget in app.number_input if widget.label in {
        "Minimum support (%)", "Minimum confidence (%)", "Minimum lift", "Maximum itemset length"
    })


def test_mining_dataset_replacement_switching_and_mapping_clear_results():
    app=mining_app()
    run_mining(app)
    select_page(app, "Association Rules")
    app.file_uploader[0].set_value(("clothing.csv",b"transaction_id,product,alternative\nA,Shirt,Hat\nA,Hat,Shoes\n","text/csv")).run()
    assert not app.exception
    assert any("No analysis has been run" in item.value for item in app.info)
    select_page(app, "Frequent Itemsets")
    run_mining(app)
    assert {metric.label:metric.value for metric in app.metric}["Total itemsets"]=="3"
    next(box for box in app.selectbox if box.label == "Product / item column").select("alternative").run()
    confirm_mapping_if_needed(app)
    run_mining(app)
    app.button(key="explore_sample").click().run(timeout=30)
    assert not app.exception and not any(header.value=="Association Rules" for header in app.subheader)


def test_single_product_and_failed_analysis_show_no_stale_results(monkeypatch):
    from src import mining_ui
    from src.data_loader import DatasetError
    app=upload_app()
    app.file_uploader[0].set_value(("single.csv",b"transaction_id,product\n001,Cable\n","text/csv")).run()
    select_page(app, "Frequent Itemsets")
    assert input_by_label(app,"Maximum itemset length").value==1
    run_mining(app)
    assert not app.exception and {metric.label:metric.value for metric in app.metric}["Total itemsets"]=="1"
    select_page(app, "Association Rules")
    assert {metric.label:metric.value for metric in app.metric}["Discovered rules"]=="0"
    assert any("analysis ran successfully" in message.value.lower() for message in app.info)
    def blocked(*args,**kwargs):
        raise DatasetError("Candidate safeguard blocked this request")
    monkeypatch.setattr(mining_ui,"run_association_analysis",blocked)
    run_mining(app)
    assert app.error and not app.exception
    assert "basketiq_mining_result" not in app.session_state


def test_real_sample_mining_uses_default_parameters():
    from src.analysis import run_association_analysis
    from src.preprocessing import clean_dataset,group_transactions,encode_transactions
    expected=run_association_analysis(encode_transactions(group_transactions(clean_dataset(load_sample_dataset())[0])))
    app=app_in_workspace()
    app.button(key="explore_sample").click().run(timeout=30)
    assert app.radio(key="navigation").value=="Overview"
    select_page(app, "Frequent Itemsets")
    run_mining(app)
    assert not app.exception and not app.error
    metrics={metric.label:metric.value for metric in app.metric}
    assert metrics["Total itemsets"]==f"{len(expected.itemsets):,}"
    select_page(app, "Association Rules")
    assert {metric.label:metric.value for metric in app.metric}["Discovered rules"]==f"{len(expected.rules):,}"


def test_basketiq_brand_assets_and_default_overview():
    from src.ui_components import ASSETS, PAGES
    assert {path.name for path in ASSETS.iterdir()} >= {"logo.svg", "icon.svg", "favicon.png", "styles.css"}
    assert "BasketIQ" in (ASSETS / "logo.svg").read_text(encoding="utf-8")
    assert (ASSETS / "favicon.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    app=app_in_workspace()
    app.button(key="explore_sample").click().run(timeout=30)
    assert not app.exception
    assert app.radio(key="navigation").value=="Overview"
    assert list(app.radio(key="navigation").options)==list(PAGES)
    assert {metric.label:metric.value for metric in app.metric}["Transactions"]=="9,835"
    assert len(app.get("plotly_chart"))==3


def test_all_navigation_sections_render_and_sample_state_is_reused(monkeypatch):
    from src import data_loader, preprocessing
    app=app_in_workspace()
    app.button(key="explore_sample").click().run(timeout=30)
    def forbidden(*args,**kwargs):
        raise AssertionError("Navigation must reuse the current session's prepared dataset")
    monkeypatch.setattr(data_loader,"load_sample_dataset",forbidden)
    monkeypatch.setattr(preprocessing,"clean_dataset",forbidden)
    for page in ("Dataset and Preprocessing","Exploratory Data Analysis","Frequent Itemsets","Association Rules","Business Insights","Overview"):
        select_page(app,page)
        assert not app.exception and not app.error


def test_mining_result_survives_navigation_and_dataset_change_clears_it():
    app=mining_app()
    run_mining(app)
    assert app.session_state["basketiq_mining_result"] is not None
    select_page(app,"Association Rules")
    assert app.session_state["basketiq_mining_result"] is not None
    select_page(app,"Dataset and Preprocessing")
    app.file_uploader[0].set_value(("replacement.csv",b"transaction_id,product\nA,Tea\nB,Cake\n","text/csv")).run()
    assert app.session_state.get("basketiq_mining_result") is None
    select_page(app,"Frequent Itemsets")
    assert any("No analysis has been run" in message.value for message in app.info)


def test_footer_and_unmined_insights_are_honest():
    app=app_in_workspace()
    app.button(key="explore_sample").click().run(timeout=30)
    select_page(app,"Business Insights")
    assert any("not available yet" in html.value for html in app.get("html"))
    assert any("penetration" in html.value for html in app.html)
    assert "Business insights" in [b.label for b in app.get("download_button")]
    assert "Association rules" not in [b.label for b in app.get("download_button")]
    footer_html = next(html.value for html in app.get("html") if "biq-footer" in html.value)
    assert "BasketIQ — Market Basket Analytics" in footer_html
    assert "Developed by" not in footer_html and "Priyam Patil" not in footer_html
    footer_css = STYLES.read_text(encoding="utf-8")
    footer_rules = footer_css.split(".biq-footer {", 1)[1].split("[data-testid=\"stMetric\"]", 1)[0]
    assert "position: fixed" not in footer_rules and "position: sticky" not in footer_rules
    assert ".biq-footer::before" not in footer_css
    ui_text=" ".join(str(getattr(item,"value","")) for name in ("title","header","subheader","caption","markdown","text") for item in app.get(name))
    assert "Internship Project" not in ui_text and "Phase 5" not in ui_text and "Codec Technologies" not in ui_text


def test_single_line_footer_is_shared_across_landing_and_workspace_pages():
    from src.ui_components import PAGES, _dark_theme_css
    app = AppTest.from_file(APP).run(timeout=30)

    def assert_footer():
        html = next(item.value for item in app.get("html") if 'class="biq-footer"' in item.value)
        assert "BasketIQ — Market Basket Analytics" in html
        assert "Market Basket Analysis</span>" not in html
        assert "Developed by" not in html and "Priyam Patil" not in html

    assert_footer()
    app.button(key="landing_launch_hero").click().run(timeout=30)
    for page in PAGES:
        select_page(app, page)
        assert_footer()
    app.button(key="basketiq_theme_toggle").click().run()
    assert app.session_state["basketiq_theme"] == "dark"
    assert "--biq-teal:#2DD4BF" in _dark_theme_css()
    for page in PAGES:
        select_page(app, page)
        assert_footer()


def test_insight_filters_pending_thresholds_and_downloads(monkeypatch):
    from src import mining_ui, preprocessing, data_loader
    app = mining_app()
    run_mining(app)
    input_by_label(app, "Minimum support (%)").set_value(90.).run()
    def forbidden(*args, **kwargs):
        raise AssertionError("Insights must reuse the applied result and prepared data")
    monkeypatch.setattr(mining_ui, "run_association_analysis", forbidden)
    monkeypatch.setattr(preprocessing, "clean_dataset", forbidden)
    monkeypatch.setattr(data_loader, "read_uploaded_csv", forbidden)
    select_page(app, "Business Insights")
    assert not app.exception and any("pending" in w.value for w in app.warning)
    assert any("Cable → Mouse" in item.value and "66.67%" in item.value for item in app.html)
    assert len(app.get("plotly_chart")) == 1
    assert {"Association rules", "Frequent itemsets", "Business insights", "Displayed recommendations only (2)"} <= {
        b.label for b in app.get("download_button")}
    app.selectbox(key="insight_rank").select("Lift").run()
    app.selectbox(key="insight_product_Cross-selling").select("Cable").run()
    input_by_label(app, "Top N").set_value(1).run()
    assert "Displayed recommendations only (1)" in [b.label for b in app.get("download_button")]
    app.selectbox(key="insight_category").select("Bundles").run()
    assert not app.exception and any("Cable + Mouse" in item.value for item in app.html)


def test_insight_replacement_mapping_and_session_privacy():
    app = mining_app()
    run_mining(app)
    select_page(app, "Business Insights")
    other = upload_app()
    other.file_uploader[0].set_value(("new.csv", b"transaction_id,product,alt\nA,Coat,Hood\n", "text/csv")).run()
    select_page(other, "Business Insights")
    assert any("Coat" in h.value for h in other.html)
    assert all("Cable" not in h.value for h in other.html)
    assert "Association rules" not in [b.label for b in other.get("download_button")]
    assert "Association rules" in [b.label for b in app.get("download_button")]
    app.file_uploader[0].set_value(("groceries.csv", b"transaction_id,product,alt\nA,Coat,Hood\n", "text/csv")).run()
    assert not app.exception and all("Cable" not in h.value for h in app.html)
    assert "Association rules" not in [b.label for b in app.get("download_button")]
    select_page(app, "Frequent Itemsets")
    run_mining(app)
    select_page(app, "Business Insights")
    assert any("no rules" in h.value for h in app.html)
    next(s for s in app.selectbox if s.label == "Product / item column").select("alt").run()
    confirm_mapping_if_needed(app)
    assert not app.exception and any("Hood" in h.value for h in app.html)
    assert not app.get("plotly_chart") and "basketiq_mining_result" not in app.session_state
    assert "Frequent itemsets" not in [b.label for b in app.get("download_button")]
    app.file_uploader[0].clear().run()
    select_page(app,"Dataset and Preprocessing")
    assert {b.label for b in app.get("download_button")} >= {
        "Download Sample Dataset", "Download CSV Template"
    }


def test_insight_empty_mining_exports_and_escaped_upload_labels():
    app = mining_app()
    input_by_label(app, "Minimum support (%)").set_value(95.).run()
    run_mining(app)
    select_page(app, "Business Insights")
    assert not app.exception and any("No frequent itemsets met" in h.value for h in app.html)
    assert {"Frequent itemsets", "Association rules"} <= {b.label for b in app.get("download_button")}
    assert not app.get("plotly_chart")

    # A perfect association supported by only one basket must not become an offer.
    payload = b"transaction_id,product\n1,<b>Coat</b>\n1,Hat\n2,Scarf\n"
    app.file_uploader[0].set_value(("<em>file</em>.csv", payload, "text/csv")).run()
    select_page(app, "Association Rules")
    run_mining(app)
    select_page(app, "Business Insights")
    markup = " ".join(h.value for h in app.html)
    assert not app.exception and "No rules passed" in markup
    assert "&lt;b&gt;Coat&lt;/b&gt;" in markup and "<b>Coat</b>" not in markup
    assert "&lt;em&gt;file&lt;/em&gt;" in markup
    assert all("Displayed recommendations" not in b.label for b in app.get("download_button"))

