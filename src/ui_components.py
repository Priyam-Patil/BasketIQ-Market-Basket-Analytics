"""Local BasketIQ branding and safely escaped presentation primitives."""

from html import escape
import base64
from functools import partial
from pathlib import Path

import streamlit as st

from src.exports import LABELS, csv_bytes

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
PAGES = ("Overview", "Dataset and Preprocessing", "Exploratory Data Analysis", "Frequent Itemsets", "Association Rules", "Business Insights")


def setup_page():
    st.session_state.setdefault("basketiq_view", "landing")
    st.session_state.setdefault("basketiq_theme", "dark" if st.query_params.get("theme") == "dark" else "light")
    initial_sidebar = "collapsed" if st.session_state["basketiq_view"] == "landing" else "auto"
    st.set_page_config(page_title="BasketIQ – Market Basket Analytics", page_icon=str(ASSETS / "favicon.png"), layout="wide", initial_sidebar_state=initial_sidebar)
    st.html(f"<style>{(ASSETS / 'styles.css').read_text(encoding='utf-8')}</style>")
    if st.session_state["basketiq_theme"] == "dark":
        st.html("<style>" + _dark_theme_css() + "</style>")
    logo = "logo-dark.svg" if st.session_state["basketiq_theme"] == "dark" else "logo.svg"
    st.logo(str(ASSETS / logo), size="large", icon_image=str(ASSETS / "icon.svg"))


def _dark_theme_css():
    """Session-scoped dark palette overrides; analytical colors remain unchanged."""
    return """
    :root{color-scheme:dark;--biq-bg:#0F172A;--biq-card:#1E293B;--biq-text:#F8FAFC;--biq-muted:#94A3B8;--biq-border:#334155;--biq-teal:#2DD4BF;--biq-on-accent:#0F172A;--biq-blue:#60A5FA;--biq-violet:#A78BFA;--biq-amber:#FBBF24;--biq-emerald:#34D399;--biq-rose:#FB7185;--biq-cyan:#22D3EE;--biq-indigo:#818CF8;--biq-shadow:0 5px 20px rgba(0,0,0,.2);--biq-shadow-hover:0 10px 28px rgba(0,0,0,.32)}
    html,body,[data-testid="stApp"],[data-testid="stMain"],[data-testid="stMainBlockContainer"]{background:#0F172A!important;color:#F8FAFC!important}
    [data-testid="stHeader"]{background:rgba(15,23,42,.97)!important;border-color:#334155!important}
    [data-testid="stSidebar"],[data-testid="stSidebarContent"]{background:#111827!important;color:#F8FAFC!important;border-color:#334155!important}
    [data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#263449!important}
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#153B3A!important;color:#5EEAD4!important}
    .biq-brand,.biq-heading,.biq-heading h1{color:#F8FAFC!important;border-color:#334155!important}
    .biq-brand span,.biq-heading p,.biq-empty p,.biq-summary small,.biq-summary span,.biq-note,.biq-opportunity small,.biq-opportunity p,.biq-facts{color:#CBD5E1!important}
    .biq-dataset,.biq-empty,.biq-summary>div,.biq-opportunity,.biq-action-categories>div,[data-testid="stMetric"],[data-testid="stPlotlyChart"],[data-testid="stDataFrame"],[data-testid="stTable"],[data-testid="stExpander"]{background:#1E293B!important;color:#F8FAFC!important;border-color:#334155!important}
    [data-testid="stMetric"]{background:linear-gradient(145deg,#1E293B 70%,#263449)!important}
    [data-testid="stWidgetLabel"] p,[data-testid="stSidebar"] [role="radiogroup"] label p,[role="tab"],[data-testid="stCaptionContainer"] p{color:#CBD5E1!important}
    [data-testid="stMetricValue"],[data-testid="stMetricValue"] *,[data-testid="stMarkdownContainer"] p,[data-testid="stExpander"] summary{color:#F8FAFC}
    [data-testid="stMetricValue"],[data-testid="stMetricValue"] *{color:#F8FAFC!important}
    [role="tab"][aria-selected="true"],[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p{color:var(--biq-teal)!important}
    .biq-badge{background:#153B3A!important}
    [data-testid="stNumberInput"] button,[data-testid="stNumberInput"] [data-baseweb="input"]{background:#263449!important;color:#F8FAFC!important}
    [data-testid="stDataFrame"] canvas{filter:invert(1) hue-rotate(180deg) brightness(.96)}
    [data-testid="stMetricLabel"],.biq-badge,.biq-tag{color:#99F6E4!important}
    [data-testid="stDataFrame"] [role="grid"],[data-testid="stTable"] table{background:#1E293B!important;color:#F8FAFC!important}
    [data-testid="stDataFrame"] [role="columnheader"],[data-testid="stTable"] th{background:#263449!important;color:#F8FAFC!important}
    [data-testid="stDataFrame"] [role="gridcell"],[data-testid="stTable"] td{background:#1E293B!important;color:#E2E8F0!important;border-color:#334155!important}
    [data-baseweb="select"]>div,[data-testid="stNumberInput"] input,[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{background:#1E293B!important;color:#F8FAFC!important;border-color:#475569!important}
    [data-baseweb="popover"] [role="listbox"],[data-baseweb="popover"] [role="option"],[role="tooltip"],[data-testid="stFileUploaderDropzone"]{background:#263449!important;color:#F8FAFC!important}
    [data-baseweb="popover"] [role="option"]:hover,[data-baseweb="popover"] [role="option"][aria-selected="true"]{background:#153B3A!important}
    [data-testid="stFileUploader"],[data-testid="stFileUploader"] section{background:#172235!important;color:#F8FAFC!important;border-color:#475569!important}
    [data-testid="stFileUploader"] [data-testid="stTooltipIcon"],[data-testid="stFileUploader"] small{color:var(--biq-muted)!important}
    [data-testid="stFileUploaderFile"],[data-testid="stFileUploaderFileName"]{background:#263449!important;color:#E2E8F0!important}
    [data-testid="stDownloadButton"] button,button[kind="secondary"]{background:#1E293B!important;color:#E2E8F0!important;border-color:#475569!important}
    [data-testid="stAlert"]{background:#1E293B!important;color:#F8FAFC!important;border-color:#475569!important}
    [data-testid="stAlert"] p,[data-testid="stAlert"] div{color:#E2E8F0!important}
    [data-testid="stAlertContainer"]{background:#263449!important}
    [data-testid="stButton"] button[kind="primary"]{color:#0F172A!important}
    .biq-action-categories>div:nth-child(2){border-top-color:#60A5FA}.biq-action-categories>div:nth-child(3){border-top-color:#A78BFA}.biq-action-categories>div:nth-child(4){border-top-color:#FBBF24}
    .biq-action-categories span{color:#5EEAD4!important}.biq-action-categories small{color:#CBD5E1!important}
    [data-testid="stSidebar"] hr{border-color:#334155!important}
    *{scrollbar-color:#475569 #111827}
    """


def render_brand():
    """Show the local top-left brand mark without external requests."""
    dark = st.session_state["basketiq_theme"] == "dark"
    logo = "logo-dark.svg" if dark else "logo.svg"
    encoded = base64.b64encode((ASSETS / logo).read_bytes()).decode("ascii")
    with st.container(key="basketiq_header", horizontal=True, horizontal_alignment="distribute"):
        st.html(f'<div class="biq-brand"><img src="data:image/svg+xml;base64,{encoded}" alt="BasketIQ — Market Basket Analytics"/><span>Discover Patterns. Unlock Insights.</span></div>')
        if st.button("Light" if dark else "Dark", icon=":material/light_mode:" if dark else ":material/dark_mode:",
                     key="basketiq_theme_toggle", help="Switch to light theme" if dark else "Switch to dark theme"):
            st.session_state["basketiq_theme"] = "light" if dark else "dark"
            if dark:
                st.query_params.pop("theme", None)
            else:
                st.query_params["theme"] = "dark"
            st.rerun()


def heading(section, title, description):
    st.html(f'<header class="biq-heading"><div class="biq-eyebrow">BASKETIQ / {escape(section)}</div><h1>{escape(title)}</h1><p>{escape(description)}</p></header>')


def dataset_badge(filename, status="Ready to explore"):
    st.html(f'<div class="biq-dataset"><span class="biq-dot" aria-hidden="true"></span><span>{escape(filename)}</span><span class="biq-badge">{escape(status)}</span></div>')


def empty_state(title, description):
    st.html(f'<section class="biq-empty"><h3>{escape(title)}</h3><p>{escape(description)}</p></section>')


def footer():
    st.html(
        '<footer class="biq-footer"><span class="biq-footer-title">BasketIQ — Market Basket Analytics</span></footer>'
    )


def download_csv(kind, data, *, displayed=False, label=None):
    """Bind this render's selection to a deferred download in the current session."""
    suffix = "-displayed" if displayed else ""
    scope = "Displayed" if displayed else "All"
    st.download_button(
        label or f"{scope} {LABELS[kind].lower()}",
        data=partial(csv_bytes, kind, data),
        file_name=f"basketiq-{kind}{suffix}.csv", mime="text/csv",
        icon=":material/download:", on_click="ignore", width="stretch",
        key=f"csv_{kind}{suffix}",
    )
