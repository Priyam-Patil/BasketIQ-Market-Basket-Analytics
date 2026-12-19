# 🛍️ BasketIQ — Market Basket Analytics

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat-square&logo=css3&logoColor=white)
![Git](https://img.shields.io/badge/Git-F05032?style=flat-square&logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white)

BasketIQ is an interactive market basket analytics platform designed to discover purchasing patterns, product associations, and actionable business insights through frequent itemset mining, association rule analysis, and interactive data visualizations.

The platform transforms raw transactional data into meaningful insights that help businesses understand customer purchasing behavior, identify frequently purchased product combinations, and support cross-selling, product placement, and promotional strategies.

## 🚀 Live Demo

- **Live Application:** [https://basketiq.streamlit.app/](https://basketiq.streamlit.app/)
- **GitHub Repository:** [Market-Basket-Analysis](https://github.com/Priyam-Patil/Market-Basket-Analysis)

## 📌 Key Features

- **Flexible Dataset Upload** — Supports CSV and XLSX files up to 40 MB, with optional sample dataset exploration.
- **Intelligent Dataset Detection** — Automatic encoding, delimiter, and basket-format detection with manual configuration options.
- **Dynamic Column Mapping** — Identifies transaction and product fields across different dataset structures.
- **Data Preprocessing** — Data validation, missing-value handling, duplicate handling, and transaction preparation.
- **Interactive Analytics** — Dynamic KPIs, product frequencies, basket-size distributions, charts, and tables.
- **Frequent Itemset Mining** — Discovers products and product combinations frequently purchased together.
- **Association Rule Analysis** — Evaluates product relationships using support, confidence, and lift.
- **Customizable Analysis** — Adjustable mining thresholds, product filters, sorting, and rule exploration.
- **Business Insights** — Supports cross-selling, product bundling, promotional planning, and retail decision-making.
- **Report Generation** — Download analytical results in CSV, Excel, and PDF formats.
- **Responsive Interface** — Modern dashboard with Light and Dark themes.

## 📈 Analytical Workspaces

BasketIQ provides six analytical workspaces covering the complete market basket analysis workflow:

| Analytical Area | Functionality |
|---|---|
| Overview | Dataset upload, configuration, summary, and analytical readiness |
| Exploratory Analysis | Product frequencies, transaction patterns, and basket distributions |
| Frequent Itemsets | Discovery of frequently purchased product combinations |
| Association Rules | Product relationships using support, confidence, and lift |
| Business Insights | Purchasing patterns and actionable retail opportunities |
| Reporting | Filtered analytical results and downloadable reports |

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Application Framework | Streamlit |
| Data Processing | Pandas, NumPy |
| Data Visualization | Plotly |
| Analytical Techniques | Frequent Itemset Mining, Association Rule Mining |
| Excel Processing | OpenPyXL |
| PDF Reporting | ReportLab |
| User Interface | Streamlit, CSS3 |
| Version Control | Git, GitHub |
| Deployment | Streamlit Community Cloud |

## 🔄 Application Workflow

1. Upload a custom dataset or explore the sample dataset.
2. Detect the dataset format and confirm relevant column mappings.
3. Validate, preprocess, and transform records into transaction baskets.
4. Explore product frequencies and purchasing patterns.
5. Configure mining thresholds and generate frequent itemsets.
6. Discover and evaluate association rules.
7. Explore business insights and download analytical reports.

All analytical results are generated exclusively from the currently selected dataset.

## 📐 Analytical Methodology

BasketIQ uses market basket analysis to identify relationships between products within transactions.

| Metric | Description |
|---|---|
| Support | Proportion of transactions containing a particular itemset |
| Confidence | Probability of purchasing a consequent product when the antecedent product is purchased |
| Lift | Strength of a product association compared with independent purchasing behavior |

These metrics help identify meaningful product associations and evaluate potential cross-selling and product bundling opportunities.

## 📂 Dataset Compatibility

BasketIQ supports multiple transactional dataset structures:

- Transaction-product records
- Variable-length basket rows
- Delimited product lists
- Multi-column baskets
- One-hot encoded transaction datasets

Supported datasets include Groceries, Market Basket Optimization, UCI Online Retail, and custom retail or e-commerce transaction datasets.

Datasets must contain meaningful basket information. Large or high-cardinality datasets remain subject to computational safety limits.

Dataset source: [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)

## ⚙️ Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/Priyam-Patil/Market-Basket-Analysis.git
cd Market-Basket-Analysis
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows:

```bash
.venv\Scripts\activate
```

Activate on macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## 🔒 Data Privacy & Reliability

- Session-isolated dataset processing.
- Secure file validation and computational safety limits.
- Dynamic analytics based on actual transaction data.
- No fabricated purchasing patterns or association rules.
- Automatic clearing of stale analytical results when datasets change.
- Clear validation messages for unsupported dataset structures.

## 🎓 Internship Project

Developed as part of a Data Analyst Internship to demonstrate practical skills in data preprocessing, exploratory data analysis, market basket analysis, association rule mining, interactive dashboard development, and business intelligence reporting.

## 👨‍💻 Developer

**Priyam Patil**

[GitHub](https://github.com/Priyam-Patil)

---

**BasketIQ — Discovering Purchasing Patterns and Meaningful Product Associations.**
