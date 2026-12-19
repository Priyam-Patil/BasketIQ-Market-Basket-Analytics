"""Session-local prepared data; navigation never repeats analytical preparation."""

from dataclasses import dataclass
from typing import Callable

import pandas as pd
import streamlit as st

from src import analysis, data_loader, preprocessing
from src.mining_ui import sync_mining_dataset


@dataclass(frozen=True)
class DatasetBundle:
    filename: str
    original_columns: list[str]
    raw: pd.DataFrame
    cleaned: pd.DataFrame
    report: preprocessing.CleaningReport
    eda: analysis.EDAResult | None
    matrix: pd.DataFrame | None
    matrix_error: str | None


def get_bundle(identity, factory: Callable[[], pd.DataFrame], filename: str, original_columns=None) -> DatasetBundle:
    sync_mining_dataset(identity)
    existing = st.session_state.get("basketiq_prepared")
    if existing is not None and existing[0] == identity:
        return existing[1]
    raw = factory()
    cleaned, report = preprocessing.clean_dataset(raw)
    eda = analysis.analyze_dataset(cleaned) if not cleaned.empty else None
    matrix, matrix_error = None, None
    if eda is not None:
        try:
            matrix = preprocessing.encode_transactions(eda.baskets)
        except data_loader.DatasetError as exc:
            matrix_error = str(exc)
    bundle = DatasetBundle(filename, original_columns or list(raw.columns), raw, cleaned, report, eda, matrix, matrix_error)
    st.session_state["basketiq_prepared"] = (identity, bundle)
    return bundle


def clear_dataset(*, keep_upload=False):
    st.session_state.pop("basketiq_prepared", None)
    if not keep_upload:
        st.session_state.pop("basketiq_raw_upload", None)
        st.session_state.pop("basketiq_excel_sheets", None)
        st.session_state.pop("basketiq_excel_raw", None)
    sync_mining_dataset(None)


def select_dataset_source(source):
    """Discard the current file and start a fresh uploader for source changes."""
    clear_dataset()
    generation = st.session_state.get("basketiq_upload_generation", 0)
    st.session_state.pop(f"transaction_upload_{generation}", None)
    st.session_state["basketiq_upload_generation"] = generation + 1
    st.session_state["dataset_source"] = source
    st.session_state["basketiq_uploader_in_sidebar"] = source == "sample"


def upload_changed():
    clear_dataset()
    st.session_state["dataset_source"] = "upload"
