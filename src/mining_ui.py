"""Session-private Apriori controls and result presentation."""

import hashlib
import math

import streamlit as st
import pandas as pd

from src import exports
from src.ui_components import download_csv

from src.analysis import DEFAULT_MINING_LIMITS, display_itemset, run_association_analysis, select_rules
from src.data_loader import DatasetError
from src.visualization import (
    PLOTLY_CONFIG,
    association_network_chart,
    frequent_itemsets_chart,
    itemset_length_chart,
    rule_ranking_chart,
    rule_scatter_chart,
)


def sync_mining_dataset(identity) -> None:
    """Invalidate applied results when source, contents, encoding, or mapping changes."""
    if st.session_state.get("basketiq_dataset") != identity:
        st.session_state.pop("basketiq_mining_result", None)
        st.session_state.pop("basketiq_pending", None)
        for key in list(st.session_state):
            if key.startswith("insight_"):
                del st.session_state[key]
        st.session_state["basketiq_dataset"] = identity


def _persistent_input(label, widget_key, default, callback_key, **kwargs):
    persistent_key = f"basketiq_control_{callback_key}"
    saved = st.session_state.get(widget_key, st.session_state.get(persistent_key, default))
    bounded = min(saved, kwargs.get("max_value", saved))
    if widget_key not in st.session_state or saved != bounded:
        st.session_state[widget_key] = bounded
        st.session_state[persistent_key] = bounded

    def remember():
        st.session_state[persistent_key] = st.session_state[widget_key]

    return st.number_input(label, key=widget_key, on_change=remember, **kwargs)


def _persisted_select(label, options, *, widget_key, default, persist_key, **kwargs):
    persistent_key = f"basketiq_control_{persist_key}"
    saved = st.session_state.get(persistent_key, default)
    if saved not in options:
        saved = default
        st.session_state[persistent_key] = saved
    if widget_key not in st.session_state:
        st.session_state[widget_key] = saved

    def remember():
        st.session_state[persistent_key] = st.session_state[widget_key]

    return st.selectbox(label, options, key=widget_key, on_change=remember, **kwargs)


def _rule_table(rules):
    table = rules.drop(columns=["antecedents", "consequents", "rule_label"]).copy()
    table["antecedent_label"] = rules["antecedents"].map(display_itemset)
    table["consequent_label"] = rules["consequents"].map(display_itemset)
    for column in ("antecedent support", "consequent support", "support", "confidence"):
        table[column + " (%)"] = table.pop(column) * 100
    table["conviction"] = table["conviction"].map(lambda value: "∞" if value == math.inf else (f"{value:.4f}" if math.isfinite(value) else "—"))
    return table.rename(columns={
        "antecedent_label": "Products purchased",
        "consequent_label": "Products also purchased",
        "antecedent support (%)": "Starting basket share (%)",
        "consequent support (%)": "Associated basket share (%)",
        "support (%)": "Joint basket share (%)",
        "confidence (%)": "Confidence (%)",
        "leverage": "Leverage",
        "conviction": "Conviction",
        "antecedent_length": "Starting products",
        "consequent_length": "Recommended products",
        "length": "Total products",
    })


def _co_purchase_counts(rules, matrix):
    """Count actual basket intersections for each selected directed rule."""
    counts = []
    for rule in rules.itertuples():
        left = matrix.loc[:, sorted(rule.antecedents)].all(axis=1)
        right = matrix.loc[:, sorted(rule.consequents)].all(axis=1)
        counts.append(int((left & right).sum()))
    return counts


def _display_itemsets(result, identity):
    itemsets = result.itemsets
    st.subheader("Frequent itemsets")
    cards = st.columns(5)
    values = [len(itemsets), int(itemsets["length"].eq(1).sum()), int(itemsets["length"].eq(2).sum()), int(itemsets["length"].gt(2).sum()), int(itemsets["length"].max()) if len(itemsets) else 0]
    labels = ("Total itemsets", "Single products", "Pairs", "Larger sets", "Largest length")
    for card, label, value in zip(cards, labels, values):
        card.metric(label, f"{value:,}", border=True)
    st.caption("These combinations appear together in shopping baskets. Support is the share of all baskets containing the complete combination; length counts distinct products.")
    if itemsets.empty:
        st.info("No product combinations met this support setting. Lower minimum support or allow longer combinations, then run the analysis again.")
        download_csv(exports.ITEMS, itemsets, label="All frequent itemsets (headers only)")
        return
    top_n = _persistent_input("Top N itemsets shown", f"item_n_{identity}", min(10, len(itemsets)), f"item_n_{identity}", min_value=1, max_value=min(100, len(itemsets)), step=1)
    left, right = st.columns(2)
    with left:
        st.plotly_chart(frequent_itemsets_chart(itemsets, top_n), width="stretch", theme=None, config=PLOTLY_CONFIG, key="itemset_support_chart", alt="Frequent product combinations ranked by transaction support")
    with right:
        st.plotly_chart(itemset_length_chart(itemsets), width="stretch", theme=None, config=PLOTLY_CONFIG, key="itemset_length_chart", alt="Count of frequent itemsets by number of products")
    view = itemsets.head(top_n).drop(columns="itemsets").copy()
    view.insert(0, "Products purchased together", itemsets.head(top_n)["itemsets"].map(display_itemset).values)
    view["support (%)"] = view.pop("support") * 100
    view = view.rename(columns={"length":"Products in combination","occurrence_count":"Transactions","support (%)":"Support (%)"})
    view = view[["Products purchased together","Transactions","Support (%)","Products in combination"]]
    with st.container(border=True):
        st.dataframe(view, hide_index=True, width="stretch",
                     column_config={"Transactions":st.column_config.NumberColumn(format="%d"),
                                    "Support (%)":st.column_config.NumberColumn(format="%.2f%%")},
                     alt="Product combinations ranked by transaction count and support")
    st.caption(f"Showing {len(view):,} of {len(itemsets):,} itemsets. Itemset names are dynamically derived from the selected data.")
    full, shown = st.columns(2)
    with full:
        download_csv(exports.ITEMS, itemsets)
    with shown:
        download_csv(exports.ITEMS, itemsets.head(top_n), displayed=True)


def _display_rules(result, identity, matrix):
    rules = result.rules
    st.subheader("Association rules")
    cards = st.columns(5)
    values = [f"{len(rules):,}", f'{rules["lift"].max():.3f}' if len(rules) else "—", f'{rules["confidence"].max():.2%}' if len(rules) else "—", f'{rules["confidence"].mean():.2%}' if len(rules) else "—", f'{rules["lift"].mean():.3f}' if len(rules) else "—"]
    metric_help = (
        "Directed product relationships that meet the applied confidence and lift thresholds.",
        "Largest lift among all rules meeting the applied thresholds.",
        "Largest share of baskets containing the starting products that also contain the associated products.",
        "Mean confidence across the complete set of rules meeting the applied thresholds.",
        "Mean lift across the complete set of rules meeting the applied thresholds.",
    )
    for card, label, value, help_text in zip(
        cards,
        ("Discovered rules", "Highest lift", "Highest confidence", "Average confidence", "Average lift"),
        values,
        metric_help,
    ):
        card.metric(label, value, border=True, help=help_text)
    with st.expander("How to read these metrics"):
        st.write("Support is the proportion of baskets containing every product in the rule. Confidence is the proportion of antecedent baskets that also contain the consequent. Lift is confidence divided by consequent support: above 1 indicates positive association, 1 indicates independence under measured frequencies, and below 1 indicates negative association. Leverage compares observed and expected joint support. Conviction measures directional deviation from independence and can be infinite at 100% confidence. Association does not establish causation and is not a guaranteed prediction.")
    if rules.empty:
        st.info("The analysis ran successfully, but no association rules satisfy the applied thresholds. This differs from an analysis that has not been run.")
        download_csv(exports.RULES, rules, label="All association rules (headers only)")
        return
    sort_col, filter_col, n_col = st.columns(3)
    with sort_col:
        sort_labels={"Lift":"lift","Confidence":"confidence","Support":"support","Leverage":"leverage"}
        sort_label = _persisted_select("Rank rules by", list(sort_labels), widget_key=f"sort_{identity}", default="Lift", persist_key=f"sort_{identity}")
        sort_by=sort_labels[sort_label]
    with filter_col:
        product = _persisted_select("Find a product", [None, *sorted(matrix.columns)], widget_key=f"product_{identity}", default=None, persist_key=f"product_{identity}", format_func=lambda value: "All products" if value is None else value, placeholder="All products")
    with n_col:
        rule_n = _persistent_input("Top N rules shown", f"rule_n_{identity}", min(10, len(rules)), f"rule_n_{identity}", min_value=1, max_value=min(100, len(rules)), step=1)
    def reset_rule_filters():
        defaults = {
            f"sort_{identity}": "Lift",
            f"product_{identity}": None,
            f"rule_n_{identity}": min(10, len(rules)),
        }
        for widget_key, value in defaults.items():
            st.session_state[widget_key] = value
            st.session_state[f"basketiq_control_{widget_key}"] = value

    st.button(
        "Reset display filters",
        key=f"reset_rule_filters_{identity}",
        help="Restore lift ranking, show all products, and return to the default row limit.",
        on_click=reset_rule_filters,
    )
    selected_all = select_rules(rules, sort_by=sort_by, top_n=None, product=product)
    selected = selected_all.head(rule_n)
    st.caption(f"{len(rules):,} rules met analytical thresholds · {len(selected_all):,} match the product filter · {len(selected):,} displayed. KPIs describe the complete discovered set.")
    friendly = pd.DataFrame({
        "Products purchased": selected["antecedents"].map(display_itemset).values,
        "Products also purchased": selected["consequents"].map(display_itemset).values,
        "Support (%)": selected["support"].values * 100,
        "Confidence (%)": selected["confidence"].values * 100,
        "Lift": selected["lift"].values,
        "Transactions together": _co_purchase_counts(selected, matrix),
    })
    with st.container(border=True):
        st.dataframe(friendly, hide_index=True, width="stretch", height=330,
                     column_config={"Support (%)":st.column_config.NumberColumn(format="%.2f%%"),
                                    "Confidence (%)":st.column_config.NumberColumn(format="%.2f%%"),
                                    "Lift":st.column_config.NumberColumn(format="%.3f"),
                                    "Transactions together":st.column_config.NumberColumn(format="%d")},
                     alt="Initial products and associated products with transaction support, confidence, lift, and co-purchase counts")
    with st.expander("Advanced rule metrics"):
        st.caption("These additional measures describe the rule mathematically. The complete values remain in the association rules CSV export.")
        st.dataframe(_rule_table(selected),hide_index=True,width="stretch",height=260,
                     alt="Advanced association rule metrics including leverage and conviction")
    full, shown = st.columns(2)
    with full:
        download_csv(exports.RULES, rules)
    with shown:
        download_csv(exports.RULES, selected, displayed=True)
    tabs = st.tabs(["Rule rankings", "Support and confidence", "Association network"])
    with tabs[0]:
        left, right = st.columns(2)
        with left:
            st.plotly_chart(rule_ranking_chart(selected_all, rule_n), width="stretch", theme=None, config=PLOTLY_CONFIG, key="rule_lift_chart", alt="Association rules ranked by lift")
        with right:
            st.plotly_chart(rule_ranking_chart(selected_all, rule_n, metric="confidence"), width="stretch", theme=None, config=PLOTLY_CONFIG, key="rule_confidence_chart", alt="Association rules ranked by confidence")
    with tabs[1]:
        st.plotly_chart(rule_scatter_chart(selected), width="stretch", theme=None, config=PLOTLY_CONFIG, key="rule_scatter_chart", alt="Support and confidence for the selected association rules, colored by lift")
    with tabs[2]:
        st.plotly_chart(association_network_chart(selected, top_n=6, max_nodes=12), width="stretch", theme=None, config=PLOTLY_CONFIG, key="rule_network_chart", alt="Directed relationships between complete antecedent and consequent itemsets")
        st.caption("For readability the network shows at most 6 rules and 12 nodes. Nodes represent complete product itemsets; arrows preserve rule direction, and multi-product sides are not split into unsupported individual relationships.")


@st.fragment
def show_mining(matrix, section="all") -> None:
    """Shared explicit-run controls; render only the active mining section."""
    identity = hashlib.sha256(repr(st.session_state.get("basketiq_dataset")).encode()).hexdigest()
    st.markdown("### Analysis controls")
    st.caption("Set thresholds, then run once. Changes to display filters and sorting do not rerun Apriori.")
    support_col, confidence_col, lift_col, length_col = st.columns(4)
    support_key, confidence_key, lift_key, length_key = (f"support_{identity}", f"confidence_{identity}", f"lift_{identity}", f"length_{identity}")
    length_default = min(3, len(matrix.columns))
    with support_col:
        support = _persistent_input("Minimum support (%)", support_key, 2.0, support_key, min_value=0.5, max_value=100.0, step=0.5,
                                    help="Share of all baskets that must contain a product combination. Lower values find less common patterns and can require more computation.") / 100
    with confidence_col:
        confidence = _persistent_input("Minimum confidence (%)", confidence_key, 30.0, confidence_key, min_value=0.0, max_value=100.0, step=5.0,
                                       help="Among baskets containing the starting products, the minimum share that must also contain the associated products.") / 100
    with lift_col:
        lift = _persistent_input("Minimum lift", lift_key, 1.0, lift_key, min_value=0.0, step=0.1,
                                 help="Lift above 1 indicates the products appear together more often than their independent basket rates would suggest.")
    with length_col:
        length = _persistent_input("Maximum itemset length", length_key, length_default, length_key, min_value=1, max_value=min(DEFAULT_MINING_LIMITS.max_length, len(matrix.columns)), step=1,
                                   help="Maximum number of distinct products considered in one combination. Larger values can substantially increase computation.")
    pending = (support, confidence, lift, length)
    st.session_state["basketiq_pending"] = pending
    required_baskets = math.ceil(support * len(matrix))
    st.caption(
        f"Dataset-aware starting point: {support:.2%} support requires at least {required_baskets:,} "
        f"of {len(matrix):,} baskets per combination. Adjust the threshold to broaden or narrow the patterns."
    )
    st.caption("Computational safeguards reject unsafe candidate workloads without sampling or truncating results.")
    if st.button("Run Analysis", key=f"run_mining_{identity}", type="primary", icon=":material/play_arrow:"):
        st.session_state.pop("basketiq_mining_result", None)
        try:
            with st.spinner("Mining frequent itemsets and generating directed rules…"):
                st.session_state["basketiq_mining_result"] = run_association_analysis(matrix, *pending)
        except DatasetError as exc:
            st.error(str(exc))
    result = st.session_state.get("basketiq_mining_result")
    if result is None:
        st.info("No analysis has been run for this dataset yet. Choose thresholds and select Run Analysis.")
        return
    if pending != result.applied_parameters:
        st.warning("Threshold changes are pending. The results below still use the applied thresholds; select Run Analysis to update them.")
    else:
        st.success("Analysis results match the applied thresholds.")
    applied_support, applied_confidence, applied_lift, applied_length = result.applied_parameters
    st.caption(f"Applied thresholds: support {applied_support:.2%} · confidence {applied_confidence:.2%} · lift ≥ {applied_lift:g} · maximum itemset length {applied_length}. Runtime: Apriori {result.apriori_seconds:.3f}s; rules {result.rule_seconds:.3f}s.")
    if section in {"all", "items"}:
        _display_itemsets(result, identity)
    if section in {"all", "rules"}:
        _display_rules(result, identity, matrix)
