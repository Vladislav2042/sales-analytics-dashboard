# Sales Analytics Dashboard

**English** | [Русский](README.ru.md)

An end-to-end data analytics project: e-commerce sales data lives in **PostgreSQL**, is loaded into
**pandas**, cleaned and enriched, analysed with **14 Seaborn** and **14 Plotly Express** figures, and
served in a **Dash** web application with filters, KPIs and CSV export. The written deliverable — a
67-page technical report with 38 figures and 10 tables — is generated from the same code with
`python-docx`.

Coursework project, cleaned up for publication. The original Russian walkthrough is kept in
[`docs/README_orig.md`](docs/README_orig.md); this file is the English overview.

## What is in the box

| Requirement | Implementation |
|---|---|
| Table in PostgreSQL with > 1000 rows, loaded into a DataFrame | `sales` table, 2500 records, read through SQLAlchemy |
| Preprocessing with pandas | 7 cleaning steps + 12 derived features, machine-readable report |
| 10–15 Seaborn plots with analysis | 14 plots + written conclusions |
| 10–15 Plotly Express plots with analysis | 14 interactive plots + written conclusions |
| Local web UI | Dash app: 4 tabs, filters, KPI strip, all 28 charts |

## Data

The `sales` table is generated with a fixed seed so every run is reproducible: 2500 base records plus
15 intentional duplicates over 2024-01-01 … 2025-06-30, with seasonality peaking in November–December,
8 regions, 6 categories, 30 products, 5 payment methods and 5 order statuses.

Roughly 125 records are deliberately corrupted — missing values, duplicates, negative quantities,
quantity outliers, stray whitespace and mixed case in text fields. Finding and repairing exactly those
defects is the point of the preprocessing stage, and every repair is counted in
`data/preprocess_report.json` and displayed in the app's *Data* tab.

## Architecture

```
PostgreSQL ──SQLAlchemy──► src/load_data.py ──► src/preprocess.py ──► data/clean.parquet
                                                                          │
                       ┌──────────────────────────────────────────────────┤
                       ▼                                                  ▼
            src/analysis_seaborn.py                            src/analysis_plotly.py
                       └──────────────► app.py (Dash) ◄───────────────────┘
                                    tools/build_report.py ──► docs/report_full.docx
```

`src/config.py` reads the `.env` file, builds the SQLAlchemy engine and resolves output directories.

## Dash app

* **Overview** — KPI cards (revenue, average order value, customers, top category, top region, average
  discount), key findings and the four main Plotly figures.
* **Plotly Express (14)** — native interactive `dcc.Graph` charts: histogram + box, box, violin, bar,
  line, scatter, donut, treemap, sunburst, density heatmap, correlation `imshow`, area, ECDF, parallel
  categories.
* **Seaborn (14)** — the same questions rendered statically through Matplotlib/Seaborn
  (histplot, boxplot, violinplot, countplot, barplot, heatmap, scatterplot, lineplot, regplot,
  stripplot, jointplot, catplot, pairplot, clustermap), cached by filter combination.
* **Data** — the PostgreSQL slice with sorting and search, CSV export, the preprocessing report and
  descriptive statistics.

Four filters (period, category, region, payment method) recompute the KPIs, both chart tabs and the
table; a reset button returns the full slice.

## Report generation

`tools/build_report.py` assembles the Word document: title page, contents, introduction, three
chapters, conclusion, references and three appendices with full source listings. Figures are generated
by `tools/make_assets.py` (SQL query outputs, schematics, Plotly exports via Kaleido) and the narrative
lives in `tools/report_content.py`. `tools/check_report.py` verifies structure and volume.

## Layout

```
sales-analytics-dashboard/
├─ app.py                     # Dash application
├─ src/
│  ├─ config.py               # .env -> SQLAlchemy engine, paths
│  ├─ load_data.py            # PostgreSQL -> DataFrame
│  ├─ preprocess.py           # cleaning + feature engineering
│  ├─ plots.py                # shared chart specifications and aggregates
│  ├─ analysis_seaborn.py     # 14 static figures
│  ├─ analysis_plotly.py      # 14 interactive figures
│  ├─ verify.py               # renders everything, dumps PNG/HTML/insights.md
│  └─ check_dash.py           # headless smoke test of the Dash app
├─ db/
│  ├─ 01_schema.sql           # sales table DDL
│  └─ 02_seed.py              # creates the database and generates 2500 records
├─ tools/                     # report assembly and asset generation
├─ data/                      # clean.parquet + preprocess_report.json (generated)
├─ docs/                      # report, insights, original README
└─ requirements.txt
```

## Quick start

Requirements: Windows/Linux, Python 3.10+, a running PostgreSQL 16 on `localhost:5432`.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Connection settings come from `.env` (copy `.env.example`):

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=shop_analytics
DB_USER=postgres
DB_PASSWORD=
```

Then, in order:

```bash
python db\02_seed.py        # creates shop_analytics, the sales table and 2500 records
python src\load_data.py     # PostgreSQL -> DataFrame
python src\preprocess.py    # cleaning + 12 features -> data/clean.parquet
python src\verify.py        # all 28 charts + textual insights -> reports/
python app.py               # http://127.0.0.1:8050
```

Headless check without a browser: `python src\check_dash.py`.

## Notes and limitations

* The dataset is synthetic by design — the exercise is the pipeline, not the business conclusions.
* The generated `data/`, `reports/` and the Word report are excluded from version control; the committed
  `docs/report_full.docx` is a rendered sample of the output.
* PostgreSQL is a hard dependency: the loading stage is deliberately not mocked with SQLite.
* Dash callbacks recompute aggregates on every filter change; at 2500 rows this is instant, at millions
  it would need pre-aggregation.

## Stack

Python 3.10+ · PostgreSQL · SQLAlchemy · pandas · NumPy · Seaborn · Matplotlib · Plotly · Dash ·
Bootstrap Components · python-docx · Kaleido · python-dotenv · Faker
