# BasketIQ — Market Basket Analytics

BasketIQ is an interactive market basket analytics platform designed to discover product relationships, understand transaction purchasing patterns and generate actionable retail insights.

Built with Python and Streamlit, the platform uses the Apriori algorithm and association rule mining to identify frequently purchased product combinations, uncover cross-selling opportunities and support data-driven business decisions.

Developed as part of my **Data Analyst Internship at Codec Technologies**.

## Live Demo

- **Live Application:** [basketiq.streamlit.app](https://basketiq.streamlit.app/)
- **GitHub Repository:** [BasketIQ-Market-Basket-Analytics](https://github.com/Priyam-Patil/BasketIQ-Market-Basket-Analytics)

## Project Overview

BasketIQ provides an end-to-end analytical workspace for transforming raw retail transaction data into meaningful business insights.

Users can upload their own datasets or explore an optional groceries sample dataset, perform data preprocessing, discover purchasing patterns, analyze product associations and export professional analytical reports.

The platform makes market basket analysis accessible through an intuitive, interactive and responsive interface.

## Key Features

### Dataset Management

- Custom CSV and Excel dataset uploads up to 20 MB.
- Optional groceries sample dataset.
- Automatic column detection and manual mapping.
- Excel worksheet selection.
- Dataset validation, cleaning and preprocessing.

### Exploratory Data Analysis

- Product frequency and transaction analysis.
- Basket size distribution.
- Purchasing pattern exploration.
- Interactive charts and statistical summaries.

### Frequent Itemset Mining

- Apriori-based frequent itemset discovery.
- Configurable minimum support thresholds.
- Identification of frequently purchased product combinations.
- Interactive itemset tables and visualizations.

### Association Rule Analysis

- Association rule generation using support, confidence and lift.
- Interactive rule filtering and sorting.
- Product relationship visualization.
- Identification of meaningful purchasing associations.

### Business Insights

- Cross-selling opportunities.
- Product bundling recommendations.
- Product placement and merchandising insights.
- Promotional opportunities.
- Dataset-driven business recommendations.

### Report Generation

- CSV, Excel and PDF exports.
- Frequent itemset and association rule reports.
- Structured business insights and recommendations.
- Downloadable analytical results for business presentations.

Complete CSV exports and Excel workbooks include all available results for the applied analysis. PDF reports summarize the dataset with charts and selected results.

### User Experience

- Modern and responsive dashboard.
- Light and Dark themes.
- Interactive feature directory.
- Smooth navigation and CSS transitions.
- Mobile, tablet and desktop compatibility.
- Session-based dataset processing.

## Analytical Workspaces

| Workspace | Description |
|---|---|
| Overview | Dataset readiness, basket statistics and product popularity. |
| Dataset and Preprocessing | Upload, validate, map and prepare datasets. |
| Exploratory Data Analysis | Explore transaction and product purchasing patterns. |
| Frequent Itemsets | Discover frequently purchased product combinations. |
| Association Rules | Analyze product relationships using association metrics. |
| Business Insights | Explore business recommendations and export reports. |

## Application Workflow

```mermaid
flowchart LR
    A[Upload Dataset] --> B[Prepare Data]
    B --> C[Explore Data]
    C --> D[Apriori Mining]
    D --> E[Association Rules]
    E --> F[Business Insights]
    F --> G[Export Reports]
```

The application processes the selected dataset, prepares transaction-level information, discovers frequent product combinations and generates association rules that support practical business recommendations.

## Analytical Methodology

BasketIQ uses **Market Basket Analysis**, a data mining technique that identifies products frequently purchased together within transactions.

The **Apriori algorithm** discovers frequent itemsets, which are then used to generate association rules.

| Metric | Description |
|---|---|
| Support | Frequency of a product combination across all transactions. |
| Confidence | Share of transactions containing the initial products that also contain the associated products. |
| Lift | Strength of a product association compared with independent purchasing behavior. |

A lift value greater than 1 indicates a positive association between products.

For example, if bread and butter frequently appear together in transactions, retailers can explore opportunities for product bundling, complementary recommendations or promotional campaigns.

Association rules identify purchasing relationships rather than causal relationships.

## Dataset Requirements

BasketIQ supports:

- CSV files (`.csv`)
- Excel workbooks (`.xlsx`)
- Maximum upload size of 20 MB

Use one product per row, with a transaction identifier and product name or code. Rows sharing the same transaction ID belong to one basket. Repeated entries of the same product in a basket are counted once.

### Example Dataset

| TransactionID | Product |
|---|---|
| T001 | Bread |
| T001 | Butter |
| T001 | Milk |
| T002 | Bread |
| T002 | Eggs |
| T003 | Milk |
| T003 | Butter |

Column names can be mapped during dataset preparation.

An optional groceries dataset is available for exploring the application without uploading a custom file.

All analytical results are generated dynamically from the active prepared dataset and selected mining parameters.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development and analytical processing |
| Streamlit | Interactive web application |
| Pandas | Data manipulation and preprocessing |
| NumPy | Numerical computations |
| MLxtend | Apriori and association rule mining |
| Plotly | Interactive data visualizations |
| OpenPyXL | Excel file handling |
| ReportLab | PDF report generation |
| CSS | Responsive styling and visual design |
| Git & GitHub | Version control |
| Streamlit Community Cloud | Application deployment |

## Application Preview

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

## Sample Dataset and Licensing

The optional Groceries sample is distributed with **arules** by Michael Hahsler, Kurt Hornik and Thomas Reutterer. The repository includes the [dataset notes](data/README.md), [provenance](data/provenance.json), [source material](data/source/) and [GPL-3 license](data/LICENSE-GPL-3.0.txt). Retain these materials when redistributing the bundled data. The dataset license does not grant a license for the application code.

Requested citation: Hahsler, Hornik and Reutterer (2006), *Implications of probabilistic data modeling for mining association rules*, in *From Data and Information Analysis to Knowledge Engineering*, pp. 598–605, Springer. See the [upstream dataset documentation](https://mhahsler.r-universe.dev/arules/doc/page/Groceries).

## Business Applications

BasketIQ can support retail and e-commerce businesses in:

- Identifying complementary products for cross-selling.
- Discovering suitable product bundles.
- Improving product placement and store layouts.
- Planning targeted promotional campaigns.
- Exploring product recommendation opportunities.
- Understanding purchasing patterns across transactions.
- Supporting data-driven merchandising decisions.

## Installation and Setup

Use Python 3.14 with the pinned dependencies in `requirements.txt`.

### 1. Clone the Repository

```bash
git clone https://github.com/Priyam-Patil/BasketIQ-Market-Basket-Analytics.git
cd BasketIQ-Market-Basket-Analytics
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the Application

```bash
python -m streamlit run app.py
```

Open `http://localhost:8501` in your browser.

No API keys or paid external services are required.

## Data Privacy and Reliability

- Session-based dataset processing.
- Independent analytical state for each user session.
- Dataset validation and invalid-input handling.
- Automatic clearing of outdated analytical results.
- Spreadsheet formula injection protection.
- Sample data loads only when explicitly selected.
- Resource safeguards limit memory use and expensive mining requests.

## Deployment

BasketIQ is deployed on Streamlit Community Cloud and is publicly accessible.

**Live Application:** [https://basketiq.streamlit.app/](https://basketiq.streamlit.app/)

## Learning Outcomes

- Data cleaning and preprocessing.
- Exploratory data analysis.
- Market basket analysis.
- Apriori and association rule mining.
- Interactive data visualization.
- Business intelligence and analytical reporting.
- Responsive dashboard development.
- Application deployment.

## Author

**Priyam Patil**

GitHub: [Priyam-Patil](https://github.com/Priyam-Patil)

---

**BasketIQ — Market Basket Analytics**

Discover product relationships. Unlock business insights. Drive smarter retail decisions.
