<img src="assets/logo.svg" alt="BasketIQ — Market Basket Analytics" width="330">

# BasketIQ

**Market Basket Analytics** · *Discover Patterns. Unlock Insights.*

**Live demo:** [basketiq.streamlit.app](https://basketiq.streamlit.app/)

BasketIQ turns retail transaction files into an interactive analysis of what people buy together. Start with your own CSV or Excel workbook, check the data, find product combinations, and export evidence for a merchandising decision. An optional groceries dataset is available for learning the workflow.

## The business problem

Popular products are easy to identify in isolation. Deciding which products to bundle, place together, or feature in a promotion requires looking at entire baskets. BasketIQ measures how common a combination is, how often one purchase accompanies another, and whether the relationship is stronger than the products' individual popularity would suggest. Use that evidence to decide which ideas deserve a controlled test.

## Dashboard

BasketIQ opens with a product landing page. Choose **Launch Analytics Workspace** to enter a clean workspace with no dataset selected. Upload a CSV or Excel workbook, or choose **Explore Sample Dataset** to try the workflow.

| Welcome · Light | Welcome · Dark |
| --- | --- |
| ![BasketIQ welcome screen in light mode](docs/screenshots/welcome.png) | ![BasketIQ welcome screen in dark mode](docs/screenshots/dark-welcome.png) |

| Landing · Light | Landing · Dark |
| --- | --- |
| ![BasketIQ landing page in light mode](docs/screenshots/landing-light.png) | ![BasketIQ landing page in dark mode](docs/screenshots/landing-dark.png) |

| Light mode | Dark mode |
| --- | --- |
| ![Light mode Overview with transactions, products, and basket KPIs](docs/screenshots/light-overview.png) | ![Dark mode Overview with basket analytics](docs/screenshots/dark-overview.png) |

| Page | What you can do |
| --- | --- |
| **Overview** | Start with the BasketIQ landing page, then launch the workspace. The empty workspace guides dataset selection; after preparation, see transaction and product counts, basket composition, popular products, and mining status. |
| **[Dataset and Preprocessing](docs/screenshots/dataset.png)** | Select the built-in dataset or upload a file. Map columns, choose an Excel worksheet, inspect cleaning results, and download templates or cleaned data. |
| **[Exploratory Data Analysis](docs/screenshots/exploratory-analysis.png)** | Explore product frequency, the share of baskets containing each product, and basket size distributions. |
| **[Frequent Itemsets](docs/screenshots/frequent-itemsets.png)** | Run Apriori, adjust the minimum support and maximum itemset size, and inspect matching combinations. |
| **[Association Rules](docs/screenshots/association-rules.png)** | Apply confidence and lift thresholds, sort and filter rules, and explore their direction in a network chart. |
| **[Business Insights](docs/screenshots/business-insights.png)** | Review cross-selling, bundling, placement, and promotion ideas alongside the supporting evidence. Download the analysis. |

### Reports

- **CSV** includes cleaned transactions, an analysis summary, product statistics, frequent itemsets, association rules, and business insights. Where filters apply, the download labels distinguish complete data from the displayed selection.
- **Excel** provides a formatted workbook with a worksheet for each available result, including cleaned transactions, statistics, mined itemsets, rules, and insights.
- **PDF** provides a branded report with charts, KPIs, cleaning notes, applied thresholds, and selected results. Use CSV or Excel for every result row.

## Use your own data

Each row represents one product in a transaction. Repeat the same transaction ID for products that share a basket.

| transaction_id | product |
| --- | --- |
| 001 | Headphones |
| 001 | USB-C cable |
| 002 | Docking station |

- **CSV:** Use comma-delimited data with unique, nonempty headers. UTF-8, UTF-16, and Windows-1252 are supported. Quote values that contain commas.
- **Excel:** Use an `.xlsx` workbook and choose a worksheet with a header row. Store transaction IDs as text to retain leading zeros.
- Use the unified **Upload Dataset** control for either format. Map other header names to the transaction and product fields. Both templates are available on the Dataset and Preprocessing page. The upload limit is 20 MB. Excel also has a 100 MB expanded archive limit and a 250,000-row worksheet limit.
- BasketIQ suggests transaction and product fields from common header names and checks whether selected product fields look like dates, times, prices, or quantities. Familiar schemas such as `Transaction` / `Item` or `InvoiceNo` / `ProductName` can prepare automatically. Open **Dataset Settings** to change columns or encoding; ambiguous mappings require confirmation before results are shown.
- After a dataset is prepared, the upload control and dataset details are in the sidebar. Upload a replacement file, select a different worksheet, or use **Remove Dataset**. Changing the dataset, encoding, worksheet or column mapping clears the previous analysis.

## How the analysis works

1. **Validate and clean.** Read the selected source, map the two required fields, trim stray whitespace, remove incomplete rows, and count a repeated product only once per basket.
2. **Explore.** Summarize product frequency and which baskets each product reaches. Report basket sizes in distinct products, independently of quantity or revenue.
3. **Mine itemsets.** Build a Boolean basket-by-product matrix. Apriori starts with frequent single products and builds larger candidates. If any subset fails the minimum support, its supersets can be pruned. Press **Run Analysis** to apply thresholds. Changing the display filters keeps the current results.
4. **Build rules and review actions.** Split frequent itemsets into directed rules, then filter on confidence and lift. Recommendations use observed counts and positive associations to shortlist ideas for testing.

| Measure | Meaning |
| --- | --- |
| **Support** | Baskets containing both sides of the rule ÷ all baskets. Measures how common the combination is. |
| **Confidence** | Baskets containing both sides ÷ baskets containing the antecedent. Measures how often the consequent appears when the antecedent is present. |
| **Lift** | Confidence ÷ the overall share of baskets containing the consequent. Above 1 indicates positive association, 1 indicates independence at the observed rates, and below 1 indicates negative association. |

### Verified groceries results

Independent basket calculations matched the app at **2% minimum support**, **30% minimum confidence**, **lift ≥ 1**, and **maximum itemset size 3**.

| Measure | Result |
| --- | ---: |
| Transactions | 9,835 |
| Product categories | 169 |
| Cleaned transaction–product records | 43,367 |
| Average distinct products per basket | 4.41 |
| Median basket size | 3 |
| Single-product / multi-product baskets | 2,159 / 7,676 |
| Frequent itemsets / association rules | 122 / 37 |
| Highest observed confidence / lift | 51.29% / 2.8421 |
| Candidate business actions | 137 |

## Bundled dataset and attribution

The sample is the **Groceries** dataset distributed with **arules**, provided by Michael Hahsler, Kurt Hornik, and Thomas Reutterer. It represents 30 days of real point-of-sale baskets with items grouped into product categories. The app reads the converted CSV offline.

Upstream declares **GPL-3** for the package. The repository keeps the [GPL license](data/LICENSE-GPL-3.0.txt), [original source material](data/source/), [provenance and hashes](data/provenance.json), and [attribution and conversion notes](data/README.md). Retain these materials together when redistributing the bundled data. The dataset notice does not grant a license for the independently written application code.

Requested citation: Michael Hahsler, Kurt Hornik, and Thomas Reutterer (2006), *Implications of probabilistic data modeling for mining association rules*, in *From Data and Information Analysis to Knowledge Engineering*, pp. 598–605, Springer. [Upstream dataset documentation](https://mhahsler.r-universe.dev/arules/doc/page/Groceries)

## Stack and architecture

Python 3.14.11 · Streamlit · pandas · NumPy · mlxtend · Plotly · openpyxl · ReportLab · pytest

`app.py` connects the dashboard views to the loader, preprocessing and analysis modules. Session state keeps each user's selected dataset and applied analysis separate. Plotly renders charts from computed results, and exporters serialize the current session's results on demand.

```text
Market-Basket-Analysis/
├── app.py                          Streamlit entry point and page routing
├── src/
│   ├── landing.py                  Responsive product landing page and workspace entry
│   ├── data_loader.py              CSV and Excel reading and column mapping
│   ├── preprocessing.py            Cleaning, grouping, and Boolean encoding
│   ├── session_data.py             Prepared dataset and session state
│   ├── analysis.py                 EDA, Apriori, and association rules
│   ├── insights.py                 Recommendation logic
│   ├── visualization.py           Plotly charts
│   ├── exports.py, reporting.py    CSV, Excel, and PDF generation
│   └── *_ui.py, ui_components.py  Dashboard controls and shared presentation
├── assets/                         Local branding, icons, landing illustration, and styles
├── data/                           Groceries, source data, and license
├── docs/screenshots/               Dashboard screenshots
├── notebooks/                      Analytical companion notebook
├── scripts/                        Dataset acquisition utility
├── tests/                          Unit and Streamlit interaction tests
├── .streamlit/config.toml          Streamlit configuration
├── pytest.ini
└── requirements.txt                 Pinned dependencies
```

## Install and run locally

Run from the project root with Python 3.14. On Windows PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On Linux or macOS:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open the local URL printed by Streamlit. Upload your own dataset or choose **Explore Sample Dataset**, then select **Run Analysis** under Frequent Itemsets. The [analytical companion notebook](notebooks/market_basket_analysis.ipynb) can be run from the repository root with a Python kernel using the project's dependencies.

## Verification

- The automated suite covers input validation, data cleaning, numerical correctness, safeguards, UI state, and exports. Run `python -m pytest -q` in the project environment.
- The final release candidate passed **239 automated tests** with zero failures. The local application and health endpoint returned HTTP 200 during isolated browser verification.
- Live browser verification passed **39 workflow checks** and tested **29 real file downloads**. It confirmed the empty welcome state, CSV/Excel equivalence, worksheet changes, removal and replacement, independent sessions, report contents, and WebSocket reconnection.
- Fresh responsive evidence includes **48 workspace page views** (six pages × four viewport sizes × Light and Dark themes), **eight landing views**, and **eight empty-workspace views**. Landing navigation links, SVG rendering, and mobile layouts were verified. Browser zoom from 80% through 200% preserved responsive layout, and Plotly wheel, drag, and double-click zoom are disabled. No page overflow, browser console errors, failed requests, or page exceptions were recorded in the responsive run.
- All eight code cells in the analytical notebook executed in a clean local kernel. A local advisory scan found no known vulnerabilities among the 55 installed packages at the time of the check.

## Privacy and limits

- Uploads and computed results remain in Streamlit session memory. Report generation works in memory without saving private files to the workspace. Public hosting still processes uploads on the server, so only upload data you are authorized to share.
- CSV and Excel exports escape formula-like strings from user data. Numeric metrics remain numeric. The application requires no API keys or paid services, and the bundled sample and branding need no external requests.
- Dataset dimensions and the size of the Apriori candidate search are bounded to limit memory and compute. Narrow the analysis by raising support or reducing maximum itemset size if mining is blocked.
- Light and Dark themes use the same calculations and preserve the applied analysis during navigation. Native browser zoom remains available. Chart zoom and pan controls are disabled to keep axes stable, with hover tooltips and chart-image exports available on applicable charts.
- Recommendations describe associations in the selected baskets. They do not estimate prices, incremental sales, profit, or causal impact. Small or unrepresentative datasets can produce unstable results.
- PDF tables summarize large results. PDF text coverage depends on ReportLab's bundled Vera fonts. Excel and CSV retain product text outside the PDF fonts' coverage.

## Streamlit Community Cloud

BasketIQ is deployed on the free [Streamlit Community Cloud](https://share.streamlit.io/) plan from the `main` branch of `Priyam-Patil/Market-Basket-Analysis`, using `app.py` as its entry point and Python 3.14. No secrets are required. Open the [live BasketIQ application](https://basketiq.streamlit.app/).

The deployed application was opened in Chrome, the optional bundled dataset loaded, and Apriori analysis completed successfully in the live workspace (122 itemsets and 37 association rules at the default thresholds). The pinned dependencies resolved to Linux x86-64 wheels for CPython 3.14. A separate Linux runtime was not available locally; successful Cloud startup provides a real hosted runtime check. [Official Community Cloud deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

**Developer** · Priyam Patil
