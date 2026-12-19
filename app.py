"""BasketIQ: interactive market basket analytics dashboard."""

import hashlib

import pandas as pd
import streamlit as st

from src.dataset_ui import sidebar
from src import exports, data_loader
from src.insights_ui import render_insights
from src.landing import render_landing
from src.ui_components import (
    download_csv,
    empty_state,
    footer,
    heading,
    render_brand,
    setup_page,
)
from src.visualization import (
    PLOTLY_CONFIG,
    basket_distribution_chart,
    basket_type_chart,
    product_frequency_chart,
    product_penetration_chart,
)


def _metric_row(items):
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        label, value, *help_text = item
        col.metric(label, value, border=True, help=help_text[0] if help_text else None)


def _section_title(title, description=None):
    st.subheader(title)
    if description:
        st.caption(description)


def render_overview(bundle):
    heading("Workspace", "Your basket overview", "See what appears in shopping baskets, how baskets are composed, and which product patterns are ready to explore.")
    if bundle is None or bundle.eda is None:
        empty_state("Choose a dataset to begin", "Your selected transactions will appear here after validation and preprocessing.")
        return

    metrics = bundle.eda.metrics
    st.caption(f"Current dataset · {bundle.filename} · {metrics.total_transactions:,} baskets ready")
    _metric_row([
        ("Transactions", f"{metrics.total_transactions:,}", "Distinct baskets remaining after data cleaning."),
        ("Unique products", f"{metrics.unique_products:,}", "Distinct product labels in the selected dataset after cleaning."),
        ("Product records", f"{metrics.transaction_product_records:,}", "Distinct transaction and product pairs; duplicate pairs count once."),
        ("Average basket", f"{metrics.average_basket_size:.2f}", "Average number of distinct products per transaction."),
    ])
    _metric_row([
        ("Multi-product baskets", f"{metrics.multi_product_percentage:.1f}%", "Share of transactions containing at least two distinct products."),
        ("Frequent itemsets", f"{len(st.session_state['basketiq_mining_result'].itemsets):,}" if st.session_state.get("basketiq_mining_result") else "Not analyzed", "Product combinations meeting the applied support and length settings."),
        ("Association rules", f"{len(st.session_state['basketiq_mining_result'].rules):,}" if st.session_state.get("basketiq_mining_result") else "Not analyzed", "Directed product relationships meeting the applied mining thresholds."),
        ("Highest lift", f"{st.session_state['basketiq_mining_result'].rules['lift'].max():.2f}" if st.session_state.get("basketiq_mining_result") and not st.session_state['basketiq_mining_result'].rules.empty else ("No rules" if st.session_state.get("basketiq_mining_result") else "Not analyzed"), "Highest lift among the currently applied association rules; values above 1 indicate positive association."),
    ])
    _section_title("Shopping patterns", "Transaction frequency reflects unique baskets, not units sold or revenue.")
    left, right = st.columns([1.35, 1])
    with left:
        st.plotly_chart(product_frequency_chart(bundle.eda.product_statistics, 8), width="stretch", key="overview_products", theme=None, config={**PLOTLY_CONFIG, "displayModeBar": False}, alt="Products appearing in the most transactions")
        leading = bundle.eda.product_statistics.iloc[0]
        st.caption(f"{leading['product']} appears in the most baskets ({leading.transaction_count:,}). Use this as a simple popularity signal, not a measure of sales volume.")
    with right:
        st.plotly_chart(basket_type_chart(bundle.eda.basket_types), width="stretch", key="overview_basket_types", theme=None, config={**PLOTLY_CONFIG, "displayModeBar": False}, alt="Share of single-product and multi-product baskets")
        st.caption(f"{metrics.multi_product_percentage:.1f}% of baskets contain more than one distinct product.")
    st.plotly_chart(basket_distribution_chart(bundle.eda.basket_distribution), width="stretch", key="overview_basket_sizes", theme=None, config={**PLOTLY_CONFIG, "displayModeBar": False}, alt="Number of baskets at each distinct product count")
    common_size = bundle.eda.basket_distribution.sort_values(
        ["transaction_count", "basket_size"], ascending=[False, True]
    ).iloc[0]
    st.caption(f"The most common basket size is {int(common_size.basket_size)} distinct products, seen in {int(common_size.transaction_count):,} baskets.")
    result = st.session_state.get("basketiq_mining_result")
    if result:
        st.info(f"Analysis applied at {result.applied_parameters[0]:.2%} support, {result.applied_parameters[1]:.2%} confidence, and lift ≥ {result.applied_parameters[2]:g}.")
    else:
        st.caption("Frequent itemsets and association rules are not analyzed yet. Use the mining sections to choose thresholds and run an analysis.")


def render_dataset(bundle, issue):
    heading("Data", "Dataset and preprocessing", "Review the selected source, validation, cleaning decisions, and encoded transaction matrix.")
    if issue:
        getattr(st, issue[0])(issue[1])
    st.caption("Download the sample file or a two-column template. Use one product per row and repeat the transaction ID for products in the same basket.")
    sample_col, template_col, excel_col = st.columns(3)
    with sample_col:
        st.download_button("Download Sample Dataset", data=data_loader.SAMPLE_PATH.read_bytes(),
                           file_name="groceries.csv", mime="text/csv", on_click="ignore",
                           icon=":material/download:", width="stretch")
    with template_col:
        st.download_button("Download CSV Template", "transaction_id,product\n",
                           file_name="transaction_template.csv", mime="text/csv", on_click="ignore",
                           icon=":material/download:", width="stretch")
    with excel_col:
        st.download_button("Download Excel Template", data=exports.workbook_template,
                           file_name="transaction_template.xlsx", mime=exports.XLSX_MIME, on_click="ignore",
                           icon=":material/download:", width="stretch")
    if bundle is None:
        if issue is None:
            st.info("Choose Upload Dataset in the sidebar to begin, or explore the sample dataset.")
        with st.expander("Dataset structure and guidance"):
            st.write("Choose a format in Dataset Settings for headerless CSV baskets, product columns, lists or one-hot matrices. For a transaction table, repeat the ID for each product in a basket.")
            st.table(pd.DataFrame({"Transaction ID": ["1001", "1001", "1002"],
                                   "Product": ["Milk", "Bread", "Eggs"]}))
        return

    raw, cleaned, report = bundle.raw, bundle.cleaned, bundle.report
    _section_title("Source data", f"{bundle.filename} · {len(raw):,} rows · {len(bundle.original_columns)} source columns")
    st.caption("Source columns: " + ", ".join(map(str, bundle.original_columns)))
    raw_tabs = st.tabs(["Dataset preview", "Cleaning summary", "Cleaned records", "Encoded matrix"])
    with raw_tabs[0]:
        raw_info = st.columns(4)
        raw_values = [report.original_rows, len(bundle.original_columns), report.original_transactions, report.original_products]
        for col, label, value in zip(raw_info, ("Raw rows", "Columns", "Transactions", "Products"), raw_values):
            col.metric(label, f"{value:,}", border=True)
        st.dataframe(raw.head(100), hide_index=True, width="stretch", height=340, alt="Preview of the selected transaction and product rows")
        st.caption(f"Showing {min(100, len(raw)):,} of {len(raw):,} rows before cleaning.")
        with st.expander("Expected dataset structure"):
            st.write("BasketIQ converts your selection to one row per product. Rows with the same transaction ID are analyzed together. Check the format and columns in Dataset Settings.")
            st.table(pd.DataFrame({"Transaction ID": ["1001", "1001", "1002"],
                                   "Product": ["Milk", "Bread", "Eggs"]}))
    with raw_tabs[1]:
        st.success(f"Cleaning status: {report.status}")
        cols = st.columns(4)
        for col, label, value in zip(cols, ("Cleaned rows", "Invalid records removed", "Duplicate pairs removed", "Total rows removed"), (report.cleaned_rows, report.invalid_rows_removed, report.duplicate_rows_removed, report.total_rows_removed)):
            col.metric(label, f"{value:,}" if isinstance(value, int) else value, border=True)
        st.caption(f"Outer whitespace normalized on {report.trimmed_rows:,} retained or removed records. Case, punctuation, and meaningful internal spaces are preserved.")
        st.dataframe(pd.DataFrame({"Measure": ["Rows", "Unique transactions", "Unique products"], "Raw": [report.original_rows, report.original_transactions, report.original_products], "Cleaned": [report.cleaned_rows, report.cleaned_transactions, report.cleaned_products]}), hide_index=True, width="stretch", alt="Raw and cleaned dataset statistics")
        for warning in report.warnings:
            st.warning(warning)
        st.caption("Blank required values are removed first. Duplicate transaction/product pairs among remaining trimmed rows are then removed, so row-removal counts do not overlap.")
    with raw_tabs[2]:
        if cleaned.empty:
            st.error("No valid records remain. Provide nonblank transaction identifiers and product names.")
        else:
            st.success(f"{len(cleaned):,} clean transaction-product records are ready.")
            st.dataframe(cleaned.head(200), hide_index=True, width="stretch", height=420,
                         column_config={"transaction_id": "Transaction ID", "product": "Product"},
                         alt="Cleaned transaction and product records")
            download_csv(exports.CLEAN, cleaned, label="Download Cleaned Dataset")
    with raw_tabs[3]:
        if bundle.matrix is None:
            st.warning(bundle.matrix_error or "A transaction matrix could not be allocated for this dataset.")
            st.caption("Exploratory analysis can still use the cleaned records, but Apriori mining needs the Boolean matrix.")
        else:
            matrix = bundle.matrix
            st.write("Each row is one basket and each column is a product. True marks presence; False marks absence. Duplicate purchases inside one basket count once.")
            st.metric("Matrix dimensions", f"{len(matrix):,} × {len(matrix.columns):,}", border=True)
            st.dataframe(matrix.iloc[:20, :20], width="stretch", alt="Boolean transaction by product presence matrix")
            st.caption(f"Preview limited to 20 × 20; matrix contains {matrix.size:,} Boolean cells.")


@st.fragment
def render_eda(bundle):
    heading("Explore", "Exploratory data analysis", "Understand product popularity, basket sizes, and how widely products appear across transactions.")
    if bundle is None or bundle.eda is None:
        if bundle is not None and bundle.cleaned.empty:
            st.error("No valid records remain after cleaning. Review the required transaction and product values on Dataset and Preprocessing.")
        empty_state("EDA is not available", "Select a dataset with valid transactions to calculate basket metrics.")
        return
    result, metrics = bundle.eda, bundle.eda.metrics
    _metric_row([
        ("Transactions", f"{metrics.total_transactions:,}", "Distinct baskets remaining after data cleaning."),
        ("Unique products", f"{metrics.unique_products:,}", "Distinct product labels in the selected dataset after cleaning."),
        ("Product records", f"{metrics.transaction_product_records:,}", "Distinct transaction and product pairs; duplicate pairs count once."),
        ("Average basket", f"{metrics.average_basket_size:.2f}", "Average number of distinct products per transaction."),
    ])
    st.caption(f"Median basket size: {metrics.median_basket_size:g} products · Most purchased: {metrics.most_frequent_product or '—'} · Multi-product baskets: {metrics.multi_product_percentage:.1f}%")
    identity = hashlib.sha256(repr(st.session_state.get("basketiq_dataset")).encode()).hexdigest()
    top_key = f"eda_top_n_{identity}"
    saved_key = f"basketiq_control_{top_key}"
    if top_key not in st.session_state:
        st.session_state[top_key] = min(max(1, st.session_state.get(saved_key, 10)), metrics.unique_products)

    def remember_top_n():
        st.session_state[saved_key] = st.session_state[top_key]

    top_n = st.number_input("Products displayed in charts (Top N)", min_value=1, max_value=max(1, min(50, metrics.unique_products)), key=top_key, on_change=remember_top_n)
    first, second = st.columns(2)
    with first:
        st.plotly_chart(product_frequency_chart(result.product_statistics, top_n), width="stretch", theme=None, config=PLOTLY_CONFIG, key="eda_top_products", alt="Products appearing in the most transactions")
        st.caption("Ranks products by the number of distinct baskets containing them. A basket counts a product once, even if the source repeats it.")
    with second:
        st.plotly_chart(product_frequency_chart(result.product_statistics, top_n, least=True), width="stretch", theme=None, config=PLOTLY_CONFIG, key="eda_least_products", alt="Products appearing in the fewest transactions")
        st.caption("Shows the least common products in this dataset. Use the result to understand assortment reach, not product sales quantity.")
    first, second = st.columns(2)
    with first:
        st.plotly_chart(basket_distribution_chart(result.basket_distribution), width="stretch", theme=None, config=PLOTLY_CONFIG, key="eda_basket_distribution", alt="Distribution of unique product counts per basket")
        common_size = result.basket_distribution.sort_values(["transaction_count", "basket_size"], ascending=[False, True]).iloc[0]
        st.caption(f"Most common basket size: {int(common_size.basket_size)} distinct products ({int(common_size.transaction_count):,} baskets).")
    with second:
        st.plotly_chart(basket_type_chart(result.basket_types), width="stretch", theme=None, config=PLOTLY_CONFIG, key="eda_basket_types", alt="Share of single-product and multi-product baskets")
        st.caption(f"{metrics.single_product_transactions:,} baskets contain one distinct product; {metrics.multi_product_transactions:,} contain more.")
    st.plotly_chart(product_penetration_chart(result.product_statistics, top_n), width="stretch", theme=None, config=PLOTLY_CONFIG, key="eda_penetration", alt="Percentage of transactions containing each popular product")
    leading = result.product_statistics.iloc[0]
    st.caption(f"Product penetration is the percentage of baskets containing an item. {leading['product']} has the highest displayed reach, in {leading.transaction_count:,} of {metrics.total_transactions:,} baskets; this does not represent unique customers.")
    with st.container(border=True):
        st.subheader("Product statistics")
        st.dataframe(result.product_statistics, hide_index=True, width="stretch", height=420, column_order=["rank", "product", "transaction_count", "penetration_pct"], column_config={"penetration_pct": st.column_config.NumberColumn("Basket penetration (%)", format="%.2f%%"), "transaction_count": st.column_config.NumberColumn("Baskets containing product", format="%,d"), "rank": "Popularity rank", "product": "Product"}, alt="Transaction frequency and penetration for each product")
    st.caption("Penetration is the percentage of unique baskets containing a product. Counts measure transaction presence, not quantity or revenue.")
    summary, products = st.columns(2)
    with summary:
        download_csv(exports.SUMMARY, bundle, label="Download Analysis Summary")
    with products:
        download_csv(exports.PRODUCTS, result.product_statistics, label="Download Product Report")


def render_mining(bundle, section):
    heading("Analyze", "Frequent itemsets" if section == "items" else "Association rules", "Find product combinations and directional co-occurrence patterns in the selected baskets.")
    if bundle is None:
        empty_state("Analysis is unavailable", "Select a dataset in the sidebar to get started.")
        return
    if bundle.matrix is None:
        st.warning(bundle.matrix_error or "The Boolean matrix is not available for this dataset.")
        return
    from src.mining_ui import show_mining
    show_mining(bundle.matrix, section=section)


def main():
    setup_page()
    render_brand()
    if render_landing():
        footer()
        return
    page, bundle, issue, welcome = sidebar()
    if issue and page != "Dataset and Preprocessing":
        getattr(st, issue[0])(issue[1])
    if page == "Overview":
        if welcome:
            if bundle is not None and bundle.eda is None:
                st.warning("No valid transactions remain. Check the mapped columns or replace the file.")
            st.html("""
            <section class="biq-welcome-workflow" aria-label="Analysis workflow">
                <h2>From transactions to decisions</h2>
                <ol>
                    <li><b>Prepare</b><span>Map the transaction and product columns. Review missing or duplicate records.</span></li>
                    <li><b>Explore</b><span>Understand basket sizes and find frequently purchased products.</span></li>
                    <li><b>Analyze</b><span>Discover associations with Apriori, review business ideas, and export your evidence.</span></li>
                </ol>
            </section>
            """)
        else:
            render_overview(bundle)
    elif page == "Dataset and Preprocessing":
        render_dataset(bundle, issue)
    elif page == "Exploratory Data Analysis":
        render_eda(bundle)
    elif page == "Frequent Itemsets":
        render_mining(bundle, "items")
    elif page == "Association Rules":
        render_mining(bundle, "rules")
    else:
        render_insights(bundle)
    footer()


if __name__ == "__main__":
    main()
