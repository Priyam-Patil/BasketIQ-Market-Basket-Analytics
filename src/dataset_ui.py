"""Session-local dataset selection and preparation."""

import hashlib
from pathlib import Path

import streamlit as st

from src import basket_formats as formats, data_loader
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
            selection = st.selectbox("CSV encoding", data_loader.ENCODINGS, key=f"csv_encoding_{digest}")
            csv_separator = st.selectbox("CSV delimiter", ["Automatic", *formats.DELIMITERS],
                                          format_func=lambda value: "Detect automatically" if value == "Automatic" else formats.DELIMITERS[value],
                                          key=f"csv_separator_{digest}")
        source_key = (digest, selection, uploaded.name)
        source_id = hashlib.sha256(repr(source_key).encode()).hexdigest()
        choices = [mode for mode in formats.FORMATS if not excel or mode != formats.ROWS]
        choice = st.radio("Dataset format", choices, key=f"layout_{source_id}",
                          help="Choose a format if the automatic suggestion does not match your file.")
        separator = ","
        if not excel:
            separator = csv_separator
        if choice == formats.ROWS:
            separator = st.selectbox("Basket separator", list(formats.DELIMITERS),
                                     format_func=formats.DELIMITERS.get, key=f"sep_{source_id}")
        raw_key = (*source_key, choice, separator)
        cached = st.session_state.get("basketiq_raw_upload")
        if cached is None or cached[0] != raw_key:
            if excel:
                workbook_key = (digest, selection, uploaded.name)
                workbook_cache = st.session_state.get("basketiq_excel_raw")
                if workbook_cache is None or workbook_cache[0] != workbook_key:
                    raw = data_loader.read_uploaded_excel(content, uploaded.name, sheet_name=selection, allow_single=True)
                    st.session_state["basketiq_excel_raw"] = (workbook_key, raw)
                else:
                    raw = workbook_cache[1]
                layout = formats.detect_table(raw) if choice == formats.AUTO else choice
            else:
                encoding = {data_loader.AUTO_ENCODING: data_loader.AUTO_ENCODING,
                            "utf-8-sig": "utf-8-sig", "utf-16": "utf-16",
                            "cp1252": "cp1252", "latin-1": "latin-1"}[selection]
                raw, layout = formats.read_csv_layout(uploaded, encoding, choice, separator)
            st.session_state["basketiq_raw_upload"] = (raw_key, raw, layout)
        else:
            _, raw, layout = cached
        st.caption(f"Reading as {layout}")
        if layout not in (formats.ROWS, formats.PAIRS):
            st.dataframe(raw.iloc[:5, :10], hide_index=True, width="stretch",
                         alt="First five source rows, up to ten columns")
        if layout != formats.PAIRS:
            return _basket_upload(raw, layout, raw_key, choice, uploaded.name)
        if len(raw.columns) < 2:
            raise data_loader.DatasetError("Select a product list or a headerless basket format, or provide two columns.")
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


def _basket_upload(raw, layout, raw_key, choice, filename):
    if layout == formats.ROWS:
        st.caption("Each row is a basket, including the first. IDs follow file order.")
        return get_bundle(("upload", *raw_key, layout), lambda: raw, filename), None

    prefix = hashlib.sha256(repr(raw_key).encode()).hexdigest()
    columns = list(raw.columns)
    suggested = formats.id_column(columns)
    ids = [None, *columns]
    identifier = st.selectbox("Transaction identifier column", ids, index=ids.index(suggested),
                              format_func=lambda v: v if v else "One basket per row", key=f"id_{prefix}")
    fields = [c for c in columns if c != identifier]
    delimiter = None
    uncertain = False
    if layout == formats.LIST:
        candidates = [c for c in fields if formats.key(c) in formats.LIST_NAMES]
        default = candidates[0] if len(candidates) == 1 else fields[0] if len(fields) == 1 else None
        column = st.selectbox("Product list column", fields, index=fields.index(default) if default else None,
                              key=f"list_{prefix}_{identifier}")
        selected = [column] if column else []
        guessed = formats.separator(raw[column]) if column else None
        labels = formats.DELIMITERS
        delimiter = st.selectbox("Product separator", list(labels), format_func=labels.get,
                                 index=list(labels).index(guessed) if guessed else None,
                                 key=f"delimiter_{prefix}_{column}")
        uncertain = not candidates
    else:
        defaults = formats.slots(fields) if layout == formats.WIDE else fields
        selected = st.multiselect("Product columns", fields, default=defaults or fields,
                                  key=f"products_{prefix}_{identifier}")
        if layout == formats.FLAGS:
            st.caption("Selected headers are products. Use 1/0, true/false or yes/no.")
        uncertain = layout == formats.WIDE and len(defaults) != len(fields)
    if not selected or (layout == formats.LIST and not delimiter):
        clear_dataset(keep_upload=True)
        return None, ("info", "Choose the product fields and separator in Dataset Settings.")
    if choice == formats.AUTO and uncertain and not st.checkbox(
            "Confirm basket format and columns", key=f"basket_confirm_{prefix}"):
        clear_dataset(keep_upload=True)
        return None, ("info", "Review the suggested format and columns in Dataset Settings.")
    identity = ("upload", *raw_key, layout, identifier, tuple(selected), delimiter)
    return get_bundle(identity, lambda: formats.expand(raw, layout, identifier, selected, delimiter),
                      filename, columns), None


def _controls():
    """Render exactly one uploader and the actions for the selected source."""
    source = st.session_state.get("dataset_source", "upload")
    generation = st.session_state.get("basketiq_upload_generation", 0)
    uploaded = st.file_uploader("Upload Dataset", type=["csv", "xlsx"], max_upload_size=40,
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
            if Path(uploaded.name).suffix.casefold() == ".xlsx":
                digest = hashlib.sha256(uploaded.getvalue()).hexdigest()
                selected_sheet = st.session_state.get(f"excel_sheet_{digest}")
                workbook_cache = st.session_state.get("basketiq_excel_raw")
                needs_read = (workbook_cache is None or workbook_cache[0][0] != digest
                              or (selected_sheet is not None and workbook_cache[0][1] != selected_sheet))
                if needs_read:
                    with st.spinner("Reading and preparing your workbook. Large files may take a few minutes…"):
                        bundle, issue = _read_upload(uploaded)
                else:
                    bundle, issue = _read_upload(uploaded)
            else:
                bundle, issue = _read_upload(uploaded)
        else:
            clear_dataset()
    except (data_loader.DatasetError, OSError) as exc:
        clear_dataset(keep_upload=uploaded is not None)
        issue = ("error", str(exc) if isinstance(exc, data_loader.DatasetError)
                 else "The bundled sample could not be opened. Restore data/groceries.csv or upload your own dataset.")
    if bundle is not None:
        st.session_state["basketiq_uploader_in_sidebar"] = True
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
    welcome = (page == "Overview" and not st.session_state.get("basketiq_uploader_in_sidebar", False)
               and st.session_state.get("dataset_source") != "sample"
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
