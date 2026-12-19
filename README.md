# 🛍️ BasketIQ — Market Basket Analytics

An interactive market basket analytics platform designed to uncover customer purchasing patterns, discover product associations and transform retail transaction data into actionable business insights through frequent itemset mining, association rule analysis and interactive data visualizations.

Developed as part of my **Data Analyst Internship at Codec Technologies**.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white)
![Mlxtend](https://img.shields.io/badge/Mlxtend-F7931E?style=flat-square)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![OpenPyXL](https://img.shields.io/badge/OpenPyXL-217346?style=flat-square)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white)
![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white)

## 🚀 Live Demo

| Resource | Link |
|---|---|
| Live Application | [Explore BasketIQ](https://basketiq.streamlit.app/) |
| GitHub Repository | [Source Code](https://github.com/Priyam-Patil/BasketIQ-Market-Basket-Analytics) |

> Hosted on Streamlit Community Cloud. The application may take a few moments to initialize after a period of inactivity.

## 📌 Project Overview

BasketIQ is an end-to-end market basket analytics platform that enables users to understand customer purchasing behavior and identify meaningful relationships between products frequently purchased together.

The platform allows users to upload custom transaction datasets or explore an optional grocery sample dataset, perform data preprocessing, discover frequent itemsets, generate association rules and explore interactive visualizations.

Using the Apriori algorithm and association rule mining techniques, BasketIQ transforms transaction data into actionable insights that can support cross-selling, product bundling, promotional planning and retail merchandising strategies.

The platform is designed to work with compatible transaction datasets across different retail and e-commerce domains rather than being restricted to grocery products.

## ✨ Key Features

### 📂 Dataset Management

- Custom CSV and XLSX dataset uploads.
- Unified dataset upload interface.
- Support for files up to 20 MB.
- Optional built-in grocery sample dataset.
- Excel worksheet selection.
- Transaction and product column mapping.
- Dataset structure validation.
- Dataset preview and summary.
- Dynamic analysis based on the selected dataset.

### 🧹 Data Cleaning and Preprocessing

- Transaction data validation.
- Missing-value handling.
- Duplicate transaction-product detection.
- Product and transaction field preparation.
- Transaction grouping.
- Basket construction.
- Preparation of transaction data for association mining.
- Preservation of analytical consistency during dataset replacement.

### 🔍 Exploratory Data Analysis

- Total transaction analysis.
- Unique product analysis.
- Transaction-product record summaries.
- Average basket size analysis.
- Product purchase frequency.
- Basket size distributions.
- Frequently purchased products.
- Customer purchasing pattern exploration.
- Interactive statistical summaries and visualizations.

### 🛒 Frequent Itemset Mining

- Frequent itemset discovery using the Apriori algorithm.
- Configurable minimum support threshold.
- Identification of frequently purchased product combinations.
- Itemset support calculations.
- Product combination rankings.
- Interactive frequent itemset tables.
- Dataset-specific analytical results.

### 🔗 Association Rule Mining

- Generation of association rules from frequent itemsets.
- Configurable support, confidence and lift thresholds.
- Antecedent and consequent product analysis.
- Identification of meaningful product relationships.
- Association rule filtering and ranking.
- Interactive rule exploration.
- Evaluation of product associations using statistical metrics.

### 📊 Interactive Data Visualization

- Product frequency visualizations.
- Basket size distribution charts.
- Frequent itemset visualizations.
- Association rule performance charts.
- Support, confidence and lift comparisons.
- Interactive chart tooltips.
- Configurable filters and rankings.
- Responsive Plotly visualizations.

### 💡 Business Insights

- Evidence-based purchasing pattern insights.
- Cross-selling recommendations.
- Product bundling opportunities.
- Product placement suggestions.
- Promotional strategy recommendations.
- Frequently associated product identification.
- Interactive recommendation filtering.
- Business insights derived from the active transaction dataset.

### 📑 Reports and Downloads

- Frequent itemset CSV exports.
- Association rule CSV exports.
- Analytical result downloads.
- Business insight and recommendation exports.
- Dataset-specific analytical reports.
- Filter-aware result exploration.
- Exportable information for further business analysis.

### 🎨 User Experience

- Modern and responsive analytics dashboard.
- Light and Dark theme support.
- Intuitive workspace navigation.
- Interactive analytical controls.
- Professional typography and consistent visual design.
- Smooth, lightweight CSS transitions.
- Clear dataset selection and analytical guidance.
- Desktop, tablet and mobile-friendly layouts.
- Informative empty states and validation feedback.

## 📊 Analytical Workspaces

| Workspace | Description |
|---|---|
| Overview | Platform introduction, dataset selection and analytical overview. |
| Dataset Management | Upload, validate, map and prepare transaction datasets. |
| Exploratory Data Analysis | Explore product frequencies, transaction statistics and basket characteristics. |
| Frequent Itemsets | Discover frequently purchased product combinations using Apriori. |
| Association Rules | Generate, filter and evaluate relationships between products. |
| Visualizations | Explore purchasing patterns and association metrics through interactive charts. |
| Business Insights | Discover cross-selling, bundling, placement and promotional opportunities. |
| Reports and Downloads | Export analytical results and business recommendations. |

## 🔄 Application Workflow

```mermaid
flowchart TD
    A[Upload Dataset or Explore Sample] --> B[Dataset Validation]
    B --> C[Column Mapping]
    C --> D[Data Cleaning and Preprocessing]
    D --> E[Transaction Basket Construction]
    E --> F[Exploratory Data Analysis]
    F --> G[Apriori Algorithm]
    G --> H[Frequent Itemset Mining]
    H --> I[Association Rule Generation]
    I --> J[Interactive Visualizations]
    J --> K[Business Insights]
    K --> L[Export Analytical Results]
```

### Working Process

1. Upload a custom transaction dataset or select the optional sample dataset.
2. Validate the dataset and confirm transaction and product column mappings.
3. Clean and prepare transaction records.
4. Group purchased products into individual transaction baskets.
5. Explore product frequencies and basket characteristics.
6. Apply the Apriori algorithm to identify frequent itemsets.
7. Generate association rules using configurable analytical thresholds.
8. Explore product relationships through interactive charts and tables.
9. Discover business insights and product recommendation opportunities.
10. Download analytical results for further evaluation.

All analytical results are generated dynamically from the currently selected and prepared dataset.

## 🧠 Analytical Methodology

BasketIQ uses market basket analysis, frequent itemset mining and association rule mining techniques to identify meaningful purchasing patterns within transaction data.

### Market Basket Analysis

Market basket analysis is a data mining technique used to identify relationships between products that customers frequently purchase together.

It helps businesses understand purchasing behavior and discover opportunities for product recommendations, cross-selling and promotional planning.

### Apriori Algorithm

The Apriori algorithm identifies frequently occurring product combinations within transaction datasets.

The algorithm uses the principle that a frequent itemset can only exist when all its subsets are also frequent.

BasketIQ applies configurable support thresholds to discover relevant product combinations and generate association rules.

### Association Rule Mining

Association rule mining identifies relationships between products using rules represented as:

**Antecedent → Consequent**

For example:

**Bread → Butter**

This rule indicates an observed purchasing relationship between bread and butter within the analyzed transactions.

Association rules describe statistical relationships and do not establish causation.

### Association Rule Metrics

| Metric | Description |
|---|---|
| Support | Measures how frequently a product combination occurs across all transactions. |
| Confidence | Measures how frequently the consequent occurs in transactions containing the antecedent. |
| Lift | Measures the strength of an association relative to the expected occurrence under independence. |

### Support

Support measures the proportion of transactions containing both products or itemsets.

```text
Support(A → B) = Transactions containing A and B / Total transactions
```

### Confidence

Confidence measures the conditional frequency of purchasing product B when product A is present.

```text
Confidence(A → B) = Support(A and B) / Support(A)
```

### Lift

Lift measures how strongly two products are associated compared with their expected independent occurrence.

```text
Lift(A → B) = Confidence(A → B) / Support(B)
```

| Lift Value | Interpretation |
|---|---|
| Lift > 1 | Positive association between products. |
| Lift = 1 | Observed occurrence is consistent with independence. |
| Lift < 1 | Negative association between products. |

Support, confidence and lift should be interpreted together when evaluating the practical relevance of an association rule.

### Illustrative Association Rule

| Antecedent | Consequent | Support | Confidence | Lift |
|---|---|---:|---:|---:|
| Bread | Butter | 0.20 | 0.60 | 1.50 |

This illustrative rule indicates that:

- Bread and butter appear together in 20% of transactions.
- 60% of transactions containing bread also contain butter.
- Their joint occurrence is 1.5 times the expected occurrence under independence.

These values are illustrative and do not represent predefined BasketIQ analytical results.

## 📂 Dataset Requirements

BasketIQ supports the following dataset formats:

| Format | Extension |
|---|---|
| Comma-Separated Values | `.csv` |
| Microsoft Excel Workbook | `.xlsx` |

**Maximum custom upload size:** 20 MB.

The dataset should contain transaction identifiers and corresponding product information.

### Supported Data Fields

| Field | Purpose |
|---|---|
| Transaction ID | Identifies individual transactions or shopping baskets. |
| Product / Item | Identifies products purchased within each transaction. |

The application supports flexible column names through transaction and product column mapping.

### Example Dataset

| Transaction ID | Product |
|---|---|
| T001 | Bread |
| T001 | Butter |
| T001 | Milk |
| T002 | Bread |
| T002 | Eggs |
| T003 | Milk |
| T003 | Butter |
| T004 | Bread |
| T004 | Butter |
| T004 | Eggs |

Each transaction identifier represents an individual shopping basket. Products sharing the same transaction identifier are grouped together during preprocessing.

The above dataset is illustrative. BasketIQ can analyze compatible transaction datasets from different business domains.

## 📚 Sample Dataset

BasketIQ includes an optional **Groceries Dataset** containing retail shopping basket transactions.

The sample dataset enables users to explore the platform and understand market basket analytics without uploading a custom file.

| Information | Details |
|---|---|
| Dataset | Groceries |
| Transactions | 9,835 |
| Unique Products | 169 |
| Transaction-Product Records | 43,367 |
| Domain | Grocery Retail |
| Analytical Purpose | Frequent itemset and association rule mining |

The bundled dataset's original source, provenance, attribution and licensing information are preserved within the repository.

The sample dataset is optional and is not automatically loaded when the application starts.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development and analytical processing. |
| Streamlit | Interactive web application and dashboard development. |
| Pandas | Data manipulation, transaction grouping and preprocessing. |
| NumPy | Numerical and statistical computations. |
| Mlxtend | Apriori frequent itemset mining and association rule generation. |
| Plotly | Interactive charts and data visualizations. |
| OpenPyXL | Excel dataset handling. |
| CSS3 | Responsive styling and visual design. |
| Git & GitHub | Version control and source code management. |
| Streamlit Community Cloud | Cloud application deployment. |

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[User Interface - Streamlit] --> B[Dataset Ingestion and Validation]
    B --> C[Column Mapping and Preprocessing]
    C --> D[Transaction Basket Construction]
    D --> E[Prepared Transaction Dataset]
    E --> F[Exploratory Data Analysis]
    E --> G[Apriori Mining Engine]
    G --> H[Frequent Itemsets]
    H --> I[Association Rule Mining]
    I --> J[Support, Confidence and Lift]
    F --> K[Interactive Plotly Visualizations]
    J --> K
    J --> L[Business Insights and Recommendations]
    L --> M[Analytical Reports and CSV Exports]
    J --> M
```

BasketIQ follows a modular architecture that separates dataset management, preprocessing, analytical calculations, frequent itemset mining, association rule generation, visualizations, business recommendations and report exports.

This structure supports maintainability, reusable analytical components and flexible transaction dataset processing.

## 💼 Business Applications

BasketIQ can support retail businesses, supermarkets, e-commerce platforms and business analysts in:

### Cross-Selling

Identify products frequently purchased together and evaluate opportunities to recommend complementary products.

### Product Bundling

Discover meaningful product combinations that can support bundle offers and promotional packages.

### Product Placement

Identify associated products that may benefit from coordinated shelf placement or online product positioning.

### Promotional Planning

Evaluate product associations to support targeted promotions and complementary product offers.

### Customer Purchasing Behavior

Understand common shopping patterns, basket characteristics and product preferences.

### E-commerce Recommendations

Use association rules to support related-product suggestions and frequently-bought-together recommendations.

### Retail Merchandising

Support merchandising decisions by identifying frequently purchased products and meaningful product relationships.

Business recommendations are derived from observed transaction patterns and should be evaluated alongside profitability, inventory availability and broader business objectives.

## ⚙️ Getting Started

### Prerequisites

- Python
- pip
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Priyam-Patil/BasketIQ-Market-Basket-Analytics.git
```

```bash
cd BasketIQ-Market-Basket-Analytics
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the virtual environment.

**Windows:**

```bash
.venv\Scripts\activate
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Application

```bash
streamlit run app.py
```

### 5. Open the Application

Visit:

[http://localhost:8501](http://localhost:8501)

No API keys, database credentials or paid external services are required.

## 🔐 Data Privacy and Reliability

- Session-based dataset processing.
- Independent analytical state for each user session.
- Dataset validation and upload restrictions.
- Transaction and product field validation.
- Automatic clearing of outdated analytical results when switching datasets.
- Configurable analytical thresholds.
- Resource-conscious analytical processing.
- Dataset-specific recommendations.
- No fabricated analytical results.

Users should avoid uploading confidential or sensitive business datasets to a public deployment without appropriate authorization.

## 🌐 Deployment

BasketIQ is deployed on **Streamlit Community Cloud**, providing browser-based access without requiring local installation.

- Interactive web-based market basket analytics.
- Responsive desktop and mobile interface.
- GitHub-based application deployment.
- Custom transaction dataset support.
- Optional sample dataset exploration.
- Integrated analytical result exports.

**Live Application:** [https://basketiq.streamlit.app/](https://basketiq.streamlit.app/)

## 🎓 Learning Outcomes

Through this project, I gained practical experience in:

- Transaction dataset validation and preprocessing.
- Data cleaning and transaction grouping.
- Exploratory data analysis.
- Market basket analysis.
- Frequent itemset mining.
- Apriori algorithm implementation.
- Association rule mining.
- Support, confidence and lift calculations.
- Customer purchasing behavior analysis.
- Statistical analysis and interactive data visualization.
- Cross-selling and product bundling strategies.
- Business intelligence and actionable insight generation.
- Analytical report generation.
- Responsive dashboard development.
- GitHub version control and cloud deployment.

## 📜 License

This project is licensed under the GNU General Public License v3.0.

See the [LICENSE](LICENSE) file for details.

The bundled sample dataset retains its original attribution and applicable licensing terms.

## 👨‍💻 Developer

**Priyam Patil**

Data Analyst Intern — Codec Technologies

- **GitHub:** [Priyam-Patil](https://github.com/Priyam-Patil)
- **Project:** [BasketIQ](https://basketiq.streamlit.app/)

---

**BasketIQ — Discover Patterns. Connect Products. Drive Smarter Decisions.**

Designed & Developed by Priyam Patil.
