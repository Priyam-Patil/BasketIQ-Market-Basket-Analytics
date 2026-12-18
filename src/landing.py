"""Premium, responsive public-facing introduction to the BasketIQ workspace."""

import base64
from pathlib import Path

import streamlit as st

LANDING_ART = Path(__file__).resolve().parents[1] / "assets" / "landing-illustration.svg"


def enter_workspace():
    """Switch views without changing the selected dataset or applied analysis."""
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
      body:has(.biq-landing) [data-testid="stMainBlockContainer"] { max-width:1440px; padding-top:4.25rem; }
    </style>
    """)

    nav, launch = st.columns([4, 1], vertical_alignment="center")
    with nav:
        st.html('<div class="biq-landing-nav" aria-label="Landing page navigation"><a href="#home">Home</a><a href="#features">Features</a><a href="#how-it-works">How It Works</a></div>')
    with launch:
        st.button("Launch Workspace", key="landing_launch_nav", type="primary",
                  icon=":material/arrow_forward:", on_click=enter_workspace, width="stretch")

    artwork = base64.b64encode(LANDING_ART.read_bytes()).decode("ascii")
    st.html(f"""
    <main class="biq-landing" id="home">
      <section class="biq-hero" aria-labelledby="biq-hero-title">
        <div class="biq-hero-copy">
          <div class="biq-kicker"><span></span> Discover Patterns. Unlock Insights.</div>
          <h1 id="biq-hero-title">Make every basket<br><em>tell a clearer story.</em></h1>
          <p class="biq-hero-lede">Turn transaction data into a practical view of what is purchased together, where products connect, and which ideas are worth exploring.</p>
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
    left, right = st.columns([1, 1], gap="small")
    with left:
        st.button("Launch Analytics Workspace", key="landing_launch_hero", type="primary",
                  icon=":material/arrow_forward:", on_click=enter_workspace, width="stretch")
    with right:
        st.html('<a class="biq-secondary-action" href="#features">Explore features <span aria-hidden="true">↓</span></a>')

    st.html("""
    <section class="biq-landing-section" id="features">
      <div class="biq-section-heading"><span class="biq-section-label">A clearer view of every transaction</span>
      <h2>Analysis that connects the whole basket</h2><p>Move from raw rows to product relationships with tools built for transaction data.</p></div>
      <div class="biq-feature-grid">
        <article class="biq-feature tone-teal"><span class="biq-feature-icon">↗</span><h3>Intelligent dataset detection</h3><p>Recognize likely transaction and product fields, with a clear manual check when headers are ambiguous.</p></article>
        <article class="biq-feature tone-cyan"><span class="biq-feature-icon">▤</span><h3>CSV and Excel processing</h3><p>Prepare a CSV or workbook worksheet, review cleaning, and confirm how baskets are grouped.</p></article>
        <article class="biq-feature tone-blue"><span class="biq-feature-icon">⌁</span><h3>Exploratory analysis</h3><p>Understand product reach, basket sizes, and purchasing frequency with interactive charts.</p></article>
        <article class="biq-feature tone-violet"><span class="biq-feature-icon">◈</span><h3>Frequent itemsets</h3><p>Find combinations that appear together often using configurable Apriori support thresholds.</p></article>
        <article class="biq-feature tone-amber"><span class="biq-feature-icon">⇢</span><h3>Association rules</h3><p>Explore directional product relationships through support, confidence, and lift.</p></article>
        <article class="biq-feature tone-emerald"><span class="biq-feature-icon">✧</span><h3>Business insights</h3><p>Turn observed co-purchases into practical ideas for cross-selling, placement, and bundles to test.</p></article>
        <article class="biq-feature tone-indigo"><span class="biq-feature-icon">▥</span><h3>Adaptive visualizations</h3><p>Explore dataset-driven charts that respond to product counts and the shape of your data.</p></article>
        <article class="biq-feature tone-rose"><span class="biq-feature-icon">⇩</span><h3>Useful reports</h3><p>Export analytical results in CSV, Excel, or PDF for further review and sharing.</p></article>
      </div>
    </section>
    <section class="biq-workflow-section" id="how-it-works">
      <div class="biq-section-heading"><span class="biq-section-label">A straightforward workflow</span><h2>Upload. Analyze. Discover.</h2></div>
      <div class="biq-steps">
        <article><span class="biq-step-number">01</span><span class="biq-step-icon">⇧</span><h3>Upload</h3><p>Import a custom CSV or Excel transaction dataset, or explore the bundled sample.</p></article>
        <article><span class="biq-step-number">02</span><span class="biq-step-icon">⌕</span><h3>Analyze</h3><p>Prepare baskets, explore the data, then apply Apriori and association-rule thresholds.</p></article>
        <article><span class="biq-step-number">03</span><span class="biq-step-icon">✦</span><h3>Discover</h3><p>Review relationships, consider testable business ideas, and download the evidence.</p></article>
      </div>
    </section>
    <section class="biq-value-section">
      <div><span class="biq-section-label">See beyond individual products</span><h2>Understand the connections in your baskets.</h2>
      <p>BasketIQ helps teams spot commonly paired products, compare how often combinations occur, and find opportunities to test in merchandising or recommendations.</p>
      <p>Designed for compatible transaction data across retail, hospitality, ecommerce, and other industries. Associations describe observed patterns; they do not establish cause or guarantee outcomes.</p></div>
      <div class="biq-value-list"><span><i>01</i>Understand product popularity and basket composition</span><span><i>02</i>Find combinations that co-occur in transactions</span><span><i>03</i>Explore cross-sell, bundle, and placement ideas</span><span><i>04</i>Keep the supporting metrics in downloadable reports</span></div>
    </section>
    <section class="biq-capabilities"><span class="biq-section-label">Built for practical analysis</span><p><b>CSV and Excel (.xlsx)</b><span>·</span><b>20 MB upload limit</b><span>·</span><b>Automatic or manual column mapping</b><span>·</span><b>Optional sample dataset</b><span>·</span><b>Apriori</b><span>·</span><b>Support, confidence, and lift</b><span>·</span><b>Interactive charts</b><span>·</span><b>CSV, Excel, and PDF reports</b></p></section>
    <section class="biq-landing-cta"><span class="biq-section-label">Start with your data</span><h2>Find the patterns inside your transactions.</h2><p>Bring a dataset you are ready to explore. Your analysis begins in the BasketIQ workspace.</p></section>
    """)
    st.button("Launch Analytics Workspace", key="landing_launch_bottom", type="primary",
              icon=":material/arrow_forward:", on_click=enter_workspace, width="stretch")
    return True
