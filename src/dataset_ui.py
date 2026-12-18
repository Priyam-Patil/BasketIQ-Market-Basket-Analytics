"""Session-local dataset selection and preparation."""

import hashlib
from pathlib import Path

import streamlit as st

from src import data_loader
from src.session_data import clear_dataset, get_bundle, select_dataset_source, upload_changed
from src.ui_components import PAGES, dataset_badge, heading


def _read_upload(uploaded):
    """Read and map the current file using its format and selected worksheet."""
    suffix = Path(uploaded.name).suffix.casefold()
    if suffix not in (".csv", ".xlsx"):
        raise data_loader.DatasetError("Choose a CSV (.csv) or Excel (.xlsx) file.")
    content = uploaded.getvalue()
    digest = hashlib.sha256(content).hexdigest()
    excel = suffix == ".xlsx"
    with st.expander("Dataset Settings", expanded=False):
        if excel:
            metadata = st.session_state.get("basketiq_excel_sheets")
            if metadata is None or metadata[0] != digest:
                metadata = (digest, data_loader.excel_sheet_names(content, uploaded.name))
                st.session_state["basketiq_excel_sheets"] = metadata
            selection = st.selectbox("Worksheet", metadata[1], key=f"excel_sheet_{digest}")
        else:
            selection = st.selectbox("CSV encoding", ("UTF-8", "UTF-16", "Windows-1252"), key=f"csv_encoding_{digest}")
        raw_key = (digest, selection, uploaded.name)
        cached = st.session_state.get("basketiq_raw_upload")
        if cached is None or cached[0] != raw_key:
            if excel:
                raw = data_loader.read_uploaded_excel(content, uploaded.name, sheet_name=selection)
            else:
                raw = data_loader.read_uploaded_csv(uploaded, encoding={"UTF-8":"utf-8-sig", "UTF-16":"utf-16", "Windows-1252":"cp1252"}[selection])
            st.session_state["basketiq_raw_upload"] = (raw_key, raw)
        else:
            raw = cached[1]
        suggested_id, suggested_product = data_loader.suggest_columns(raw)
        options = [None, *raw.columns]
        mapping_key = hashlib.sha256(repr(raw_key).encode()).hexdigest()
        st.caption("BasketIQ detects likely columns automatically. Change them here if needed.")
        def empty_label(value):
            return "Select a column" if value is None else value
        transaction = st.selectbox("Transaction identifier column", options, index=options.index(suggested_id),
                                   format_func=empty_label, key=f"transaction_column_{mapping_key}")
        product = st.selectbox("Product / item column", options, index=options.index(suggested_product),
                               format_func=empty_label, key=f"product_column_{mapping_key}")
        warnings = data_loader.column_mapping_warnings(raw, transaction, product)
        for warning in warnings:
            st.caption(warning)
        confident = data_loader.mapping_is_confident(raw, transaction, product) and not warnings
        confirmed = confident
        if transaction and product and not confident:
            confirmed = st.checkbox(
                "I confirm these columns identify each basket and product",
                key=f"confirm_mapping_{mapping_key}",
                help="Confirm only when each transaction value groups one basket and each product value identifies an item.",
            )
    if transaction is None or product is None:
        clear_dataset(keep_upload=True)
        return None, ("info", "Open Dataset Settings and choose the transaction and product columns.")
    if transaction == product:
        clear_dataset(keep_upload=True)
        return None, ("error", "Transaction and product columns must be different. Choose two columns.")
    if warnings:
        clear_dataset(keep_upload=True)
        return None, ("warning", warnings[0])
    if not confirmed:
        clear_dataset(keep_upload=True)
        return None, ("info", "Confirm the selected columns in Dataset Settings to prepare this dataset.")
    identity = ("upload", *raw_key, transaction, product)
    with st.spinner("Validating and preparing your baskets…"):
        bundle = get_bundle(identity, lambda: data_loader.normalize_columns(raw, transaction, product),
                            uploaded.name, list(raw.columns))
    return bundle, None


def _controls():
    """Render exactly one uploader and the actions for the selected source."""
    source = st.session_state.get("dataset_source", "upload")
    generation = st.session_state.get("basketiq_upload_generation", 0)
    uploaded = st.file_uploader("Upload Dataset", type=["csv", "xlsx"], max_upload_size=20,
                                key=f"transaction_upload_{generation}", on_change=upload_changed)
    with st.container(horizontal=True):
        if source != "sample":
            st.button("Explore Sample Dataset", icon=":material/dataset:", key="explore_sample",
                      on_click=select_dataset_source, args=("sample",), width="stretch")
        if uploaded is not None or source == "sample":
            st.button("Remove Dataset", icon=":material/delete_outline:", key="remove_dataset",
                      on_click=select_dataset_source, args=("upload",), width="stretch")
    bundle, issue = None, None
    try:
        if source == "sample":
            identity = ("sample", data_loader.SAMPLE_PATH.stat().st_mtime_ns)
            with st.spinner("Preparing grocery baskets…"):
                bundle = get_bundle(identity, data_loader.load_sample_dataset, "groceries.csv")
        elif uploaded is not None:
            bundle, issue = _read_upload(uploaded)
        else:
            clear_dataset()
    except (data_loader.DatasetError, OSError) as exc:
        clear_dataset(keep_upload=uploaded is not None)
        issue = ("error", str(exc) if isinstance(exc, data_loader.DatasetError)
                 else "The bundled sample could not be opened. Restore data/groceries.csv or upload your own dataset.")
    if bundle is not None:
        dataset_badge(bundle.filename, "Ready" if len(bundle.cleaned) else "Needs attention")
        format_name = Path(bundle.filename).suffix.upper().lstrip(".")
        st.caption(f"{format_name} · {bundle.report.cleaned_transactions:,} baskets · {bundle.report.cleaned_products:,} products")
    return bundle, issue


def sidebar():
    """Show navigation and place the single uploader in the welcome screen or sidebar."""
    with st.sidebar:
        if st.button("Home", icon=":material/home:", key="workspace_home", width="stretch"):
            st.session_state["basketiq_navigation"] = st.session_state.get("navigation", "Overview")
            st.session_state["basketiq_view"] = "landing"
            st.rerun()
        if "navigation" not in st.session_state:
            saved = st.session_state.get("basketiq_navigation", "Overview")
            st.session_state["navigation"] = saved if saved in PAGES else "Overview"
        page = st.radio("Workspace", PAGES, key="navigation")
        st.session_state["basketiq_navigation"] = page
        st.divider()
        st.markdown("**DATA SOURCE**")
    prepared = st.session_state.get("basketiq_prepared")
    welcome = (page == "Overview" and st.session_state.get("dataset_source") != "sample"
               and (prepared is None or prepared[1].eda is None))
    if welcome:
        with st.sidebar:
            st.caption("Choose a dataset on Overview to get started.")
        heading("Workspace", "Understand what shoppers buy together",
                "Upload transaction data to find frequent product combinations and discover evidence for better merchandising decisions.")
        with st.container(key="welcome_upload", border=True):
            bundle, issue = _controls()
        if bundle is not None and bundle.eda is not None:
            # Move the same uploader to its regular sidebar location once preparation succeeds.
            st.rerun()
    else:
        with st.sidebar:
            bundle, issue = _controls()
            if bundle is None and issue is None:
                st.caption("No dataset selected.")
    return page, bundle, issue, welcome
