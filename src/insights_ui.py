"""Business Insights presentation and session-bound CSV selections."""

from html import escape
from functools import partial

import streamlit as st

from src import exports
from src.insights import BUNDLE, CATEGORIES, CROSS, generate_insights, rank_recommendations
from src.reporting import generate_pdf_report
from src.ui_components import download_csv, empty_state, heading
from src.visualization import PLOTLY_CONFIG, opportunity_chart

MESSAGES = {
    "not_run": "Recommendations are not available yet",
    "no_itemsets": "No frequent itemsets met the applied support threshold",
    "no_rules": "Frequent itemsets were found, but no rules met the applied thresholds",
    "no_positive": "No rules passed the positive association screen",
}


def _products(names):
    return " + ".join(escape(name) for name in names)


def _card(row, number):
    direction = f"{_products(row.antecedents)} → {_products(row.consequents)}"
    title = direction if row.category == CROSS else _products(row.products)
    reference = "" if row.category == CROSS else f"<small>Supporting rule · {direction}</small>"
    return f"""
    <article class="biq-opportunity tone-{CATEGORIES.index(row.category)}">
      <div class="biq-tag">{escape(row.category)} · {number:02d}</div>
      <h3>{title}</h3>{reference}
      <div class="biq-facts"><span><b>{row.occurrence_count:,}</b> baskets with this pattern</span>
        <span><b>{len(row.products)}</b> products involved</span></div>
      <p>{escape(row.explanation)}</p>
      <p class="biq-action">{escape(row.action)}</p>
    </article>"""


def _summary(report, eda):
    st.subheader("Key findings")
    metrics = eda.metrics
    leading = eda.product_statistics.iloc[0]
    count = f"{len(report.recommendations):,}" if report.state != "not_run" else "Not analyzed"
    st.html(f"""
    <div class="biq-summary">
      <div><small>Most purchased</small><strong>{escape(leading["product"])}</strong>
        <span>{leading.transaction_count:,} baskets · {leading.penetration_pct:.2f}% penetration</span></div>
      <div><small>Products per basket</small><strong>{metrics.average_basket_size:.2f}</strong>
        <span>Average · median {metrics.median_basket_size:g}</span></div>
      <div><small>Multi-product baskets</small><strong>{metrics.multi_product_percentage:.1f}%</strong>
        <span>{metrics.multi_product_transactions:,} multi · {metrics.single_product_transactions:,} single</span></div>
      <div><small>Recommendations</small><strong>{count}</strong>
        <span>Across all categories</span></div>
    </div>""")
    with st.expander("Purchasing patterns and strongest associations"):
        for row in report.observations:
            names = _products(row.products)
            st.html(f"<p class='biq-note'><b>{names or row.category}</b> · {escape(row.explanation)}</p>")
        for metric in ("lift", "confidence"):
            best = rank_recommendations(report.recommendations, category=CROSS, sort_by=metric, top_n=1)
            if best:
                row = best[0]
                st.html(f"<p class='biq-note'><b>Highest {metric} among suggestions</b> · "
                        f"{_products(row.antecedents)} → {_products(row.consequents)} "
                        f"({row.lift:.3f}× lift, {row.confidence:.2%} confidence, {row.occurrence_count:,} baskets)</p>")


@st.fragment
def _opportunities(rows):
    st.subheader("Recommended Business Actions")
    st.caption("Ideas to test using patterns observed in the selected baskets. Each category has a different business use.")
    totals = {name: sum(r.category == name for r in rows) for name in CATEGORIES}
    category_help = {
        "Cross-selling": "Suggest related items together at checkout or on product pages.",
        "Bundles": "Test an optional offer for products often found in the same basket.",
        "Placement": "Test placing commonly paired products near each other.",
        "Promotions": "Test a shared campaign for a frequently observed combination.",
    }
    st.html('<div class="biq-action-categories">' + "".join(
        f'<div><strong>{escape(name)}</strong><span>{count:,} ideas</span><small>{escape(category_help[name])}</small></div>'
        for name, count in totals.items()) + '</div>')
    category_col, product_col, sort_col, limit_col = st.columns([1.2, 1.5, 1, .9])
    category = category_col.selectbox("Category", CATEGORIES, key="insight_category")
    options = sorted({p for row in rows if row.category == category for p in row.products})
    product = product_col.selectbox("Product", options, index=None, placeholder="All products",
                                    key=f"insight_product_{category}")
    order = sort_col.selectbox("Rank by", ["Support", "Confidence", "Lift"], key="insight_rank")
    matches = rank_recommendations(rows, category=category, product=product, sort_by=order.lower())
    limit = max(1, min(20, len(matches)))
    n = limit_col.number_input("Top N", min_value=1, max_value=limit, value=min(3, limit),
                               disabled=not matches, key=f"insight_top_{limit}")

    def reset_insight_filters():
        st.session_state["insight_category"] = CATEGORIES[0]
        st.session_state["insight_rank"] = "Support"
        for key in list(st.session_state):
            if key.startswith("insight_product_"):
                st.session_state[key] = None
            elif key.startswith("insight_top_"):
                st.session_state[key] = 3

    st.button(
        "Reset recommendation filters",
        key="insight_reset_filters",
        help="Return to the first recommendation category, all products, support ranking, and the default card count.",
        on_click=reset_insight_filters,
    )
    if not matches:
        st.info("No matching experiments in this category. Try another category or clear the product filter.")
        return
    shown = matches[:n]
    st.caption(f"Showing {len(shown)} of {len(matches):,} matches. Confidence and lift refer to the indicated rule.")
    cards = "".join(_card(row, i) for i, row in enumerate(shown, 1))
    st.html(f'<div class="biq-cards">{cards}</div>')
    with st.expander("View supporting evidence"):
        for index, row in enumerate(shown, 1):
            label = f"{index}. {' + '.join(row.antecedents)} → {' + '.join(row.consequents)}"
            st.write(f"{label} · {row.occurrence_count:,} baskets · support {row.support:.2%} · confidence {row.confidence:.2%} · lift {row.lift:.3f}.")
    download_csv(exports.INSIGHTS, shown, displayed=True,
                 label=f"Displayed recommendations only ({len(shown)})")
    if category in (CROSS, BUNDLE) and len(matches) > 1:
        st.caption("Comparison across all matches, independent of card order. Up to ten results.")
        st.plotly_chart(opportunity_chart(matches, category, min(n, 10)), width="stretch", config=PLOTLY_CONFIG,
                        key="opportunity_plot", theme=None,
                        alt="Baskets containing each full bundle" if category == BUNDLE
                        else "Lift relative to the overall frequency of each suggested itemset")


def _downloads(bundle, result, report):
    st.subheader("Complete CSV exports")
    st.caption("Includes all rows for the current dataset and applied thresholds. Display filters and Top N are ignored.")
    files = [(exports.CLEAN, bundle.cleaned), (exports.SUMMARY, bundle),
             (exports.PRODUCTS, bundle.eda.product_statistics),
             (exports.INSIGHTS, report.observations + report.recommendations)]
    if result is None:
        st.caption("The insights file contains observations only. Run Analysis to enable itemset and rule downloads.")
    else:
        files.extend([(exports.ITEMS, result.itemsets), (exports.RULES, result.rules)])
        if result.rules.empty:
            st.caption("Empty results download as column headers only.")
    for i in range(0, len(files), 3):
        for column, (kind, data) in zip(st.columns(3), files[i:i + 3]):
            with column:
                download_csv(kind, data, label=exports.LABELS[kind])
    st.subheader("Formatted reports")
    st.caption("The workbook contains all available rows. The PDF is a summary with charts and selected results.")
    excel, pdf = st.columns(2)
    with excel:
        st.download_button("Download Excel Workbook",
                           data=partial(exports.workbook_bytes, bundle, result,
                                        report.observations + report.recommendations),
                           file_name="basketiq-analysis.xlsx", mime=exports.XLSX_MIME,
                           icon=":material/download:", on_click="ignore", width="stretch")
    with pdf:
        st.download_button("Download Complete PDF Report", data=partial(generate_pdf_report, bundle, result),
                           file_name="basketiq-analysis.pdf", mime="application/pdf",
                           icon=":material/download:", on_click="ignore", width="stretch")


def render_insights(bundle):
    heading("Insights", "Business Insights", "Explore purchasing patterns and choose experiments to test.")
    if bundle is None or bundle.eda is None:
        empty_state("No valid baskets available", "Select a dataset with valid transaction IDs and products.")
        return
    result = st.session_state.get("basketiq_mining_result")
    report = generate_insights(bundle.eda, result)
    detail = "Basket statistics only"
    if result is not None:
        support, confidence, lift, length = result.applied_parameters
        detail = (f"Applied · support ≥ {support:.2%} · confidence ≥ {confidence:.2%} · "
                  f"lift ≥ {lift:g} · maximum length {length}")
        if st.session_state.get("basketiq_pending", result.applied_parameters) != result.applied_parameters:
            st.warning("Threshold edits are pending. Recommendations and downloads still use the applied thresholds.")
    st.html(f'<div class="biq-note"><b>{escape(bundle.filename)}</b> · {detail}</div>')
    _summary(report, bundle.eda)
    if report.recommendations:
        _opportunities(report.recommendations)
    elif bundle.matrix_error:
        st.warning(f"Mining is unavailable. {bundle.matrix_error}")
    else:
        guidance = {
            "not_run": "Open Frequent Itemsets or Association Rules, review thresholds and select Run Analysis.",
            "no_itemsets": "Review minimum support on Frequent Itemsets. The basket statistics above are still available.",
            "no_rules": "Check the itemset length and thresholds on Association Rules. A rule needs at least two products.",
            "no_positive": "Suggestions require at least two joint baskets, 30% confidence and lift above 1. Review the full rules before testing an offer.",
        }
        empty_state(MESSAGES[report.state], guidance[report.state])
    st.caption("Associations describe observed baskets. They cannot establish causation or predict profit. "
               "Validate each idea against a control group before rolling it out.")
    with st.expander("How recommendations are selected"):
        st.write("Rules must meet the applied thresholds, occur together in at least two baskets, "
                 "have at least 30% confidence and lift above 1. Small samples can be unstable. "
                 "Support ranks by reach. Confidence measures the observed share of left-side baskets "
                 "containing the right side. Lift compares that share with the overall rate. "
                 "Ties use basket count, confidence, lift and product names.")
        st.write("Each direction is a separate checkout suggestion. Each distinct combination is one bundle, "
                 "with the highest-confidence direction shown as evidence. Placement uses pairs. "
                 "Promotions require some baskets with the left side but without the complete right side.")
    _downloads(bundle, result, report)
