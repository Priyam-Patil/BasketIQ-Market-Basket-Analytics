"""Premium, responsive public-facing introduction to the BasketIQ workspace."""

import base64
from pathlib import Path

import streamlit as st

LANDING_ART = Path(__file__).resolve().parents[1] / "assets" / "landing-illustration.svg"


def enter_workspace(page=None, source=None):
    """Open a workspace section while preserving the current analysis state."""
    from src.session_data import select_dataset_source
    from src.ui_components import PAGES

    page = page or st.session_state.get("basketiq_navigation", "Overview")
    if page not in PAGES:
        page = "Overview"
    st.session_state["basketiq_navigation"] = page
    # Keep the existing sidebar radio widget in sync when a feature action
    # switches workspaces after the user has already visited the workspace.
    st.session_state["navigation"] = page
    if source is not None:
        select_dataset_source(source)
    st.session_state["basketiq_view"] = "workspace"


def render_landing():
    """Render the landing page; return True while the landing view is active."""
    if st.session_state.get("basketiq_view", "landing") != "landing":
        return False

    st.html("""
    <style>
      body:has(.biq-landing) [data-testid="stSidebar"],
      body:has(.biq-landing) [data-testid="stSidebarCollapsedControl"],
      body:has(.biq-landing) [data-testid="stLogo"],
      body:has(.biq-landing) [data-testid="stHeaderLogoContainer"] { display:none!important; }
      body:has(.biq-landing) [data-testid="stMainBlockContainer"] { max-width:1440px; padding-top:4.1rem; }
    </style>
    """)

    nav_space, nav, launch = st.columns([1, 2, 1], vertical_alignment="center")
    with nav_space:
        st.empty()
    with nav:
        st.html('<div class="biq-landing-nav" aria-label="Landing page navigation"><a href="#home">Home</a><a href="#features">Features</a><a href="#how-it-works">How It Works</a></div>')
    with launch:
        st.button("Launch Workspace", key="landing_launch_nav", type="primary",
                  icon=":material/arrow_forward:", on_click=enter_workspace, width="content")

    artwork = base64.b64encode(LANDING_ART.read_bytes()).decode("ascii")
    st.html(f"""
    <main class="biq-landing" id="home">
      <section class="biq-hero" aria-labelledby="biq-hero-title">
        <div class="biq-hero-copy">
          <div class="biq-kicker"><span></span> Discover Patterns. Unlock Insights.</div>
          <h1 id="biq-hero-title">Discover product relationships.<br><em>Drive smarter retail decisions.</em></h1>
          <p class="biq-hero-lede">Explore what appears together in transaction data, understand the strength of those relationships, and find evidence-based ideas to test.</p>
          <div class="biq-hero-note">For retail, hospitality, ecommerce, and other transaction-based data.</div>
        </div>
        <div class="biq-hero-art" role="img" aria-label="Illustration of baskets, product relationships, and an analytics chart">
          <div class="biq-art-glow"></div>
          <img class="biq-landing-illustration" src="data:image/svg+xml;base64,{artwork}" alt="Product pairs connected to a basket pattern bar chart"/>
          <div class="biq-art-caption"><b>From rows to relationships</b><span>Explore patterns in your own transaction data</span></div>
        </div>
      </section>
    </main>
    """)
    with st.container(key="landing_hero_actions"):
        left, right = st.columns([1, 1], gap="small")
        with left:
            st.button("Upload Dataset", key="landing_launch_hero", type="primary",
                      icon=":material/upload_file:", on_click=enter_workspace,
                      args=("Overview",), width="stretch")
        with right:
            st.button("Explore Sample Dataset", key="landing_explore_sample", type="secondary",
                      icon=":material/dataset:", on_click=enter_workspace,
                      args=("Overview", "sample"), width="stretch")
    st.html('<div class="biq-hero-upload-note">CSV or Excel (.xlsx) · Up to 20 MB · Your uploaded data stays in your session</div>')
    st.html('<a class="biq-secondary-action biq-explore-all" href="#features">Explore All Features <span aria-hidden="true">↓</span></a>')

    st.html("""
    <section class="biq-landing-section" id="features">
      <div class="biq-section-heading"><span class="biq-section-label">A clearer view of every transaction</span>
      <h2>Analysis that connects the whole basket</h2><p>Move from raw rows to product relationships with tools built for transaction data.</p></div>
    </section>
    """)

    features = (
        ("detect", "teal", "↗", "Dataset detection and validation", "Identify likely transaction and product fields, validate the source, and flag ambiguous mappings for review.", "Dataset and Preprocessing", "Review dataset"),
        ("clean", "cyan", "▤", "Data cleaning and preparation", "Review removed blanks and duplicate basket-product rows before analysis.", "Dataset and Preprocessing", "Review preparation"),
        ("eda", "blue", "⌁", "Exploratory data analysis", "Understand product frequency, basket composition, and product reach with interactive charts.", "Exploratory Data Analysis", "Explore patterns"),
        ("itemsets", "violet", "◈", "Frequent itemset mining", "Find combinations that appear together often using configurable Apriori support thresholds.", "Frequent Itemsets", "View itemsets"),
        ("rules", "amber", "⇢", "Association rule analysis", "Explore directed product relationships through support, confidence, and lift.", "Association Rules", "Explore rules"),
        ("metrics", "indigo", "∑", "Support, confidence, and lift", "Compare rule frequency, conditional co-occurrence, and association strength with clear metric definitions.", "Association Rules", "Understand rules"),
        ("relationships", "cyan", "⌘", "Product relationships", "Inspect observed connections between products without implying that association proves cause.", "Association Rules", "View relationships"),
        ("crosssell", "emerald", "✧", "Cross-selling opportunities", "Find positively associated product suggestions grounded in observed transaction rules.", "Business Insights", "Explore cross-selling"),
        ("bundles", "rose", "◫", "Product bundling", "Review frequent combinations as bundle ideas for business experimentation.", "Business Insights", "Explore bundles"),
        ("placement", "violet", "⇄", "Placement and promotions", "Use co-purchase patterns to identify placement and promotion ideas worth testing.", "Business Insights", "Explore opportunities"),
        ("recommendations", "teal", "✓", "Business recommendations", "Review actions alongside their observed transaction evidence and limitations.", "Business Insights", "View recommendations"),
        ("reports", "amber", "⇩", "CSV, Excel, and PDF reports", "Export dataset-specific analysis, with complete metrics available in the reports.", "Business Insights", "Open reports"),
    )
    for row_start in range(0, len(features), 3):
        columns = st.columns(3, gap="small")
        for col, feature in zip(columns, features[row_start:row_start + 3]):
            key, tone, icon, title, description, page, action = feature
            with col:
                with st.container(key=f"landing_feature_{key}"):
                    st.html(
                        f'<article class="biq-feature tone-{tone}"><span class="biq-feature-icon" aria-hidden="true">{icon}</span>'
                        f'<h3>{title}</h3><p>{description}</p></article>'
                    )
                    st.button(action, key=f"landing_feature_open_{key}",
                              on_click=enter_workspace, args=(page,),
                              icon=":material/arrow_forward:", width="stretch")

    st.html("""
    <section class="biq-workflow-section" id="how-it-works">
      <div class="biq-section-heading"><span class="biq-section-label">A straightforward workflow</span><h2>Upload → Prepare → Analyze → Discover → Export</h2></div>
      <div class="biq-steps">
        <article><span class="biq-step-number">01</span><span class="biq-step-icon">⇧</span><h3>Upload</h3><p>Choose a CSV or Excel transaction file, or start with the optional sample.</p></article>
        <article><span class="biq-step-number">02</span><span class="biq-step-icon">⌕</span><h3>Prepare</h3><p>Confirm the basket and product fields, then review the cleaning summary.</p></article>
        <article><span class="biq-step-number">03</span><span class="biq-step-icon">◫</span><h3>Analyze</h3><p>Explore basket patterns and run Apriori with your chosen thresholds.</p></article>
        <article><span class="biq-step-number">04</span><span class="biq-step-icon">✦</span><h3>Discover</h3><p>Review directional product relationships and evidence-based opportunities.</p></article>
        <article><span class="biq-step-number">05</span><span class="biq-step-icon">⇩</span><h3>Export</h3><p>Download the current dataset’s results as CSV, Excel, or PDF reports.</p></article>
      </div>
    </section>
    <section class="biq-value-section">
      <div><span class="biq-section-label">See beyond individual products</span><h2>Understand the connections in your baskets.</h2>
      <p>BasketIQ helps teams spot commonly paired products, compare how often combinations occur, and find opportunities to test in merchandising or recommendations.</p>
      <p>Designed for compatible transaction data across retail, hospitality, ecommerce, and other industries. Associations describe observed patterns; they do not establish cause or guarantee outcomes.</p></div>
      <div class="biq-value-list"><span><i>01</i>Understand product popularity and basket composition</span><span><i>02</i>Find combinations that co-occur in transactions</span><span><i>03</i>Explore cross-sell, bundle, and placement ideas</span><span><i>04</i>Keep the supporting metrics in downloadable reports</span></div>
    </section>
    <section class="biq-capabilities"><span class="biq-section-label">Built for practical analysis</span><p><b>CSV and Excel (.xlsx)</b><span>·</span><b>20 MB upload limit</b><span>·</span><b>Automatic or manual column mapping</b><span>·</span><b>Optional sample dataset</b><span>·</span><b>Apriori</b><span>·</span><b>Support, confidence, and lift</b><span>·</span><b>Interactive charts</b><span>·</span><b>CSV, Excel, and PDF reports</b><span>·</span><b>Session-local analysis</b></p></section>
    <section class="biq-landing-cta"><span class="biq-section-label">Start with your data</span><h2>Find the patterns inside your transactions.</h2><p>Bring a dataset you are ready to explore. Uploaded datasets and results remain in your application session.</p></section>
    """)

    with st.container(key="landing_bottom_action"):
        st.button("Upload Dataset", key="landing_launch_bottom", type="primary",
                  icon=":material/upload_file:", on_click=enter_workspace,
                  args=("Overview",), width="stretch")
    return True
