# BasketIQ — Market Basket Analytics

An interactive data analytics platform designed to discover customer purchasing patterns, frequent product combinations, association rules and actionable business insights from transactional datasets.

Developed as part of my **Data Analyst Internship at Codec Technologies**.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white)

## Live Demo

| Resource | Link |
|---|---|
| Live Application | [Explore BasketIQ](https://basketiq.streamlit.app/) |
| GitHub Repository | [Source Code](https://github.com/Priyam-Patil/BasketIQ-Market-Basket-Analytics) |

## Project Overview

BasketIQ opens with a product landing page and an empty analytics workspace. Upload a CSV or Excel transaction file to begin, or choose the optional groceries sample. The landing page never loads sample data or displays made-up analytics automatically.

The landing page centers the product introduction and data actions, then groups its implemented capabilities into a compact feature directory. Each feature action opens the relevant data, EDA, itemset, association-rule, or business-insight workspace directly. The five-step workflow is Upload → Prepare → Analyze → Discover → Export. Dataset preparation and analysis remain session-local.

BasketIQ transforms transactional data into meaningful purchasing insights using market basket analysis and association rule mining.

The platform helps businesses understand customer buying behavior, identify frequently purchased product combinations and discover cross-selling opportunities through interactive visualizations and analytical reports.

## Key Features

- Custom CSV and Excel dataset uploads.
- Optional sample dataset exploration.
- Intelligent column mapping and dataset validation.
- Data cleaning and transaction preprocessing.
- Apriori-based frequent itemset mining.
- Association rule analysis using support, confidence and lift.
- Interactive analytical dashboards and visualizations.
- Configurable analytical thresholds and filters.
- Product recommendations and business insights.
- CSV, Excel and PDF report downloads.
- Responsive interface with Light and Dark themes.
- Session-local handling of uploaded datasets and analysis results.

The landing feature directory includes dataset detection and validation, cleaning and preparation, exploratory analysis, frequent itemsets, association rules and their metrics, product relationships, cross-selling, bundles, placement and promotion ideas, business recommendations, and CSV/Excel/PDF reports.

## Analytical Methodology

| Metric | Description |
|---|---|
| Support | Frequency of an itemset across transactions. |
| Confidence | Likelihood of purchasing one item given another. |
| Lift | Strength of an association relative to independent purchasing behavior. |
| Apriori | Algorithm used to discover frequent itemsets and generate association rules. |

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Application Framework | Streamlit |
| Data Processing | Pandas, NumPy |
| Market Basket Analysis | Apriori Algorithm |
| Data Visualization | Plotly |
| Report Generation | CSV, Excel, PDF |
| Deployment | Streamlit Community Cloud |
| Version Control | Git, GitHub |

## Screenshots

| Landing page — light | Landing page — dark |
|---|---|
| ![BasketIQ landing page in light mode](docs/screenshots/landing-light.png) | ![BasketIQ landing page in dark mode](docs/screenshots/landing-dark.png) |

| Overview — light | Overview — dark |
|---|---|
| ![Overview in light mode](docs/screenshots/light-overview.png) | ![Overview in dark mode](docs/screenshots/dark-overview.png) |

| Dataset preparation | Exploratory analysis |
|---|---|
| ![Dataset and preprocessing workspace](docs/screenshots/dataset.png) | ![Exploratory analysis workspace](docs/screenshots/exploratory-analysis.png) |

| Frequent itemsets | Association rules |
|---|---|
| ![Frequent itemsets workspace](docs/screenshots/frequent-itemsets.png) | ![Association rules workspace](docs/screenshots/association-rules.png) |

| Business insights | |
|---|---|
| ![Business insights workspace](docs/screenshots/business-insights.png) | |

## Sample dataset and attribution

The optional Groceries sample is distributed with **arules** by Michael Hahsler, Kurt Hornik and Thomas Reutterer. The repository includes the [dataset notes](data/README.md), [provenance](data/provenance.json), [source material](data/source/) and [GPL-3 license](data/LICENSE-GPL-3.0.txt). Retain these materials when redistributing the bundled data. The dataset license does not grant a license for the application code.

Requested citation: Hahsler, Hornik and Reutterer (2006), *Implications of probabilistic data modeling for mining association rules*, in *From Data and Information Analysis to Knowledge Engineering*, pp. 598–605, Springer. See the [upstream dataset documentation](https://mhahsler.r-universe.dev/arules/doc/page/Groceries).

## Testing

Run `python -m pytest -q` in the project environment. The latest full local regression run passed **248 tests**. Fresh browser verification covered every landing feature action, all six workspaces, dataset selection, analysis, downloads, responsive layouts, and independent sessions. The latest responsive pass covered 307 checks and 98 screenshots across Light/Dark modes and viewports from 320px mobile through desktop.

## Business Applications

- Customer purchasing behavior analysis.
- Product bundling and cross-selling opportunities.
- Retail product placement optimization.
- Data-driven promotional strategies.
- Product association and recommendation analysis.

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Priyam-Patil/BasketIQ-Market-Basket-Analytics.git
cd BasketIQ-Market-Basket-Analytics
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Application

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## Learning Outcomes

Through this project, I gained practical experience in:

- Data cleaning and preprocessing.
- Exploratory data analysis.
- Market basket analysis and association rule mining.
- Interactive dashboard development.
- Business intelligence and data visualization.
- Automated testing and cloud deployment.

## Developer

**Priyam Patil**

- GitHub: [Priyam-Patil](https://github.com/Priyam-Patil)
- Project: [BasketIQ](https://basketiq.streamlit.app/)

---

**BasketIQ — Discover patterns. Understand purchases. Drive smarter decisions.**

Designed & Developed by Priyam Patil.
