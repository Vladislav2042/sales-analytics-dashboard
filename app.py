
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache" / "matplotlib"))

import dash  # noqa: E402
import dash_bootstrap_components as dbc  # noqa: E402
import pandas as pd  # noqa: E402
from dash import Input, Output, dash_table, dcc, html  # noqa: E402

from src.analysis_plotly import PLOTLY_PLOTS  # noqa: E402
from src.analysis_seaborn import SEABORN_PLOTS, close, fig_to_png_data_uri  # noqa: E402
from src.config import get_settings  # noqa: E402
from src.plots import money, num  # noqa: E402
from src.preprocess import load_or_build, load_report  # noqa: E402

DF = load_or_build()
REPORT = load_report()
SETTINGS = get_settings()

# Графики, которым нужна вся ширина страницы.
WIDE_PLOTS = {
    "s12_category_by_region_facet", "s13_pairplot", "s14_region_category_clustermap",
    "p08_region_category_treemap", "p09_category_product_sunburst", "p14_parallel_categories",
    "p11_correlation_imshow", "s06_correlation_heatmap",
}

_PNG_CACHE: dict[tuple[str, tuple], str] = {}

DATE_MIN = DF["order_date"].min().date()
DATE_MAX = DF["order_date"].max().date()
CATEGORY_OPTIONS = sorted(DF["category"].astype(str).unique())
REGION_OPTIONS = sorted(DF["region"].astype(str).unique())
PAYMENT_OPTIONS = sorted(DF["payment_type"].astype(str).unique())


# --------------------------------------------------------------------------- #
# Фильтрация и построение блоков
# --------------------------------------------------------------------------- #
def filter_df(
    start_date: str | None,
    end_date: str | None,
    categories: list[str] | None,
    regions: list[str] | None,
    payments: list[str] | None,
) -> pd.DataFrame:
    df = DF
    if start_date:
        df = df[df["order_date"] >= pd.to_datetime(start_date)]
    if end_date:
        df = df[df["order_date"] <= pd.to_datetime(end_date)]
    if categories:
        df = df[df["category"].astype(str).isin(categories)]
    if regions:
        df = df[df["region"].astype(str).isin(regions)]
    if payments:
        df = df[df["payment_type"].astype(str).isin(payments)]
    return df


def filter_signature(start_date, end_date, categories, regions, payments) -> tuple:
    return (
        start_date or "",
        end_date or "",
        tuple(sorted(categories or [])),
        tuple(sorted(regions or [])),
        tuple(sorted(payments or [])),
    )


def kpi_card(title: str, value: str, subtitle: str = "") -> dbc.Card:
    return dbc.Card(
        dbc.CardBody(
            [
                html.Div(title, className="text-muted small text-uppercase"),
                html.H4(value, className="mb-0"),
                html.Div(subtitle, className="text-muted small"),
            ]
        ),
        class_name="h-100 shadow-sm",
    )


def build_kpi(df: pd.DataFrame) -> list[dbc.Col]:
    if df.empty:
        return [dbc.Col(dbc.Alert("Нет данных под выбранные фильтры", color="warning"))]

    top_category = df.groupby("category", observed=True)["revenue"].sum().idxmax()
    top_region = df.groupby("region", observed=True)["revenue"].sum().idxmax()
    cards = [
        kpi_card("Выручка", money(df["revenue"].sum()), f"{len(df)} заказов"),
        kpi_card("Средний чек", money(df["total_amount"].mean()),
                 f"медиана {money(df['total_amount'].median())}"),
        kpi_card("Клиентов", num(df["customer_name"].nunique(), 0),
                 f"позиций: {df['product'].nunique()}"),
        kpi_card("Топ-категория", str(top_category),
                 money(df.loc[df["category"] == top_category, "revenue"].sum())),
        kpi_card("Топ-регион", str(top_region),
                 money(df.loc[df["region"] == top_region, "revenue"].sum())),
        kpi_card("Средняя скидка", f"{num(df['discount_pct'].mean())}%",
                 f"со скидкой: {num(df['has_discount'].mean() * 100)}% заказов"),
    ]
    return [dbc.Col(card, width=12, md=6, xl=2, class_name="mb-3") for card in cards]


def plot_card(title: str, body: Any, insight: str, wide: bool = False) -> dbc.Col:
    card = dbc.Card(
        [
            dbc.CardHeader(html.B(title)),
            dbc.CardBody(body),
            dbc.CardFooter(html.Small(insight, className="text-muted")),
        ],
        class_name="h-100 shadow-sm",
    )
    return dbc.Col(card, width=12, xl=12 if wide else 6, class_name="mb-4")


def safe_insight(spec, df: pd.DataFrame) -> str:
    """Текстовый вывод графика; сбой анализа не должен ломать вкладку."""
    try:
        return spec.insight(df)
    except Exception as exc:  # noqa: BLE001
        return f"Анализ недоступен для текущего среза данных: {exc}"


def plotly_card(spec, df: pd.DataFrame, index: int | None = None) -> dbc.Col:
    try:
        body: Any = dcc.Graph(figure=spec.builder(df), config={"displaylogo": False})
    except Exception as exc:  # noqa: BLE001
        body = dbc.Alert(f"Не удалось построить график: {exc}", color="danger")
    title = f"{index}. {spec.title}" if index else spec.title
    return plot_card(title, body, safe_insight(spec, df), wide=spec.key in WIDE_PLOTS)


def seaborn_card(spec, df: pd.DataFrame, signature: tuple, index: int | None = None) -> dbc.Col:
    try:
        body: Any = html.Img(src=seaborn_png(spec, df, signature), style={"width": "100%"})
    except Exception as exc:  # noqa: BLE001
        body = dbc.Alert(f"Не удалось построить график: {exc}", color="danger")
    title = f"{index}. {spec.title}" if index else spec.title
    return plot_card(title, body, safe_insight(spec, df), wide=spec.key in WIDE_PLOTS)


def build_plotly_tab(df: pd.DataFrame) -> list:
    if df.empty:
        return [dbc.Alert("Нет данных под выбранные фильтры", color="warning")]
    return [plotly_card(spec, df, index) for index, spec in enumerate(PLOTLY_PLOTS, start=1)]


def seaborn_png(spec, df: pd.DataFrame, signature: tuple) -> str:
    key = (spec.key, signature)
    if key not in _PNG_CACHE:
        if len(_PNG_CACHE) > 60:
            _PNG_CACHE.clear()
        figure = spec.builder(df)
        _PNG_CACHE[key] = fig_to_png_data_uri(figure)
        close(figure)
    return _PNG_CACHE[key]


def build_seaborn_tab(df: pd.DataFrame, signature: tuple) -> list:
    if df.empty:
        return [dbc.Alert("Нет данных под выбранные фильтры", color="warning")]
    return [seaborn_card(spec, df, signature, index) for index, spec in enumerate(SEABORN_PLOTS, start=1)]


def build_data_tab(df: pd.DataFrame) -> list:
    if df.empty:
        return [dbc.Alert("Нет данных под выбранные фильтры", color="warning")]

    view = df.copy()
    view["order_date"] = view["order_date"].dt.strftime("%Y-%m-%d")
    for column in view.columns:
        if str(view[column].dtype) == "category":
            view[column] = view[column].astype(str)
    view = view.round(2)

    report_rows = [{"Показатель": k, "Значение": str(v)} for k, v in REPORT.items()]
    numeric_summary = (
        df[["quantity", "unit_price", "discount", "total_amount", "revenue"]]
        .describe()
        .round(2)
        .reset_index()
        .rename(columns={"index": "Показатель"})
        .to_dict("records")
    )

    return [
        dbc.Row(
            [
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader(html.B("Предобработка данных (пункт 2 ТЗ)")),
                            dbc.CardBody(
                                dash_table.DataTable(
                                    data=report_rows,
                                    columns=[{"name": "Показатель", "id": "Показатель"},
                                             {"name": "Значение", "id": "Значение"}],
                                    style_cell={"textAlign": "left", "fontSize": 13},
                                    style_header={"fontWeight": "bold"},
                                )
                            ),
                        ],
                        class_name="h-100 shadow-sm",
                    ),
                    width=12, xl=5, class_name="mb-4",
                ),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader(html.B("Описательные статистики")),
                            dbc.CardBody(
                                dash_table.DataTable(
                                    data=numeric_summary,
                                    columns=[{"name": c, "id": c} for c in numeric_summary[0]],
                                    style_cell={"textAlign": "right", "fontSize": 13},
                                    style_header={"fontWeight": "bold"},
                                )
                            ),
                        ],
                        class_name="h-100 shadow-sm",
                    ),
                    width=12, xl=7, class_name="mb-4",
                ),
            ]
        ),
        dbc.Card(
            [
                dbc.CardHeader(html.B(f"Данные из PostgreSQL ({len(view)} строк после фильтрации)")),
                dbc.CardBody(
                    dash_table.DataTable(
                        data=view.to_dict("records"),
                        columns=[{"name": c, "id": c} for c in view.columns],
                        page_size=15,
                        sort_action="native",
                        filter_action="native",
                        export_format="csv",
                        style_table={"overflowX": "auto"},
                        style_cell={"fontSize": 12, "textAlign": "left", "maxWidth": 180},
                        style_header={"fontWeight": "bold"},
                    )
                ),
            ],
            class_name="mb-4 shadow-sm",
        ),
    ]


# --------------------------------------------------------------------------- #
# Разметка
# --------------------------------------------------------------------------- #
def filter_panel() -> dbc.Card:
    return dbc.Card(
        dbc.CardBody(
            [
                html.H5("Фильтры", className="card-title"),
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.Label("Период заказов", className="small text-muted"),
                                dcc.DatePickerRange(
                                    id="filter-dates",
                                    min_date_allowed=DATE_MIN,
                                    max_date_allowed=DATE_MAX,
                                    start_date=DATE_MIN,
                                    end_date=DATE_MAX,
                                    display_format="DD.MM.YYYY",
                                ),
                            ],
                            width=12, md=6, xl=3, class_name="mb-2",
                        ),
                        dbc.Col(
                            [
                                html.Label("Категории", className="small text-muted"),
                                dcc.Dropdown(id="filter-category", options=CATEGORY_OPTIONS,
                                             value=[], multi=True, placeholder="Все категории"),
                            ],
                            width=12, md=6, xl=3, class_name="mb-2",
                        ),
                        dbc.Col(
                            [
                                html.Label("Регионы", className="small text-muted"),
                                dcc.Dropdown(id="filter-region", options=REGION_OPTIONS,
                                             value=[], multi=True, placeholder="Все регионы"),
                            ],
                            width=12, md=6, xl=3, class_name="mb-2",
                        ),
                        dbc.Col(
                            [
                                html.Label("Способ оплаты", className="small text-muted"),
                                dcc.Dropdown(id="filter-payment", options=PAYMENT_OPTIONS,
                                             value=[], multi=True, placeholder="Все способы"),
                            ],
                            width=12, md=6, xl=3, class_name="mb-2",
                        ),
                    ]
                ),
                dbc.Button("Сбросить фильтры", id="btn-reset", color="secondary",
                           outline=True, size="sm", class_name="mt-2"),
            ]
        ),
        class_name="mb-4 shadow-sm",
    )


app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP],
                title="Анализ продаж интернет-магазина")
server = app.server

app.layout = dbc.Container(
    [
        dbc.Row(
            dbc.Col(
                [
                    html.H2("Анализ продаж интернет-магазина", className="mb-1"),
                    html.Div(
                        f"Источник: PostgreSQL {SETTINGS.host}:{SETTINGS.port}/{SETTINGS.dbname}, "
                        f"таблица sales — {len(DF)} записей после предобработки "
                        f"({DATE_MIN:%d.%m.%Y} – {DATE_MAX:%d.%m.%Y})",
                        className="text-muted mb-3",
                    ),
                ]
            )
        ),
        filter_panel(),
        dbc.Row(id="kpi-row", class_name="mb-2"),
        dcc.Tabs(
            id="tabs",
            value="tab-overview",
            children=[
                dcc.Tab(
                    label="Обзор",
                    value="tab-overview",
                    children=[html.Div(id="overview-tab-content", className="pt-3")],
                ),
                dcc.Tab(
                    label=f"Plotly Express ({len(PLOTLY_PLOTS)})",
                    value="tab-plotly",
                    children=[html.Div(id="plotly-tab-content", className="pt-3")],
                ),
                dcc.Tab(
                    label=f"Seaborn ({len(SEABORN_PLOTS)})",
                    value="tab-seaborn",
                    children=[
                        dcc.Loading(
                            html.Div(id="seaborn-tab-content", className="pt-3"),
                            type="default",
                        )
                    ],
                ),
                dcc.Tab(
                    label="Данные",
                    value="tab-data",
                    children=[html.Div(id="data-tab-content", className="pt-3")],
                ),
            ],
        ),
        html.Footer(
            f"Seaborn и Plotly Express построены по {len(DF)} записям таблицы sales "
            f"(PostgreSQL {SETTINGS.dbname}).",
            className="text-muted small text-center py-4",
        ),
    ],
    fluid=True,
    class_name="py-4",
)


# --------------------------------------------------------------------------- #
# Колбэки
# --------------------------------------------------------------------------- #
@app.callback(
    Output("kpi-row", "children"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
    Input("filter-category", "value"),
    Input("filter-region", "value"),
    Input("filter-payment", "value"),
)
def update_kpi(start_date, end_date, categories, regions, payments):
    df = filter_df(start_date, end_date, categories, regions, payments)
    return build_kpi(df)


@app.callback(
    Output("overview-tab-content", "children"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
    Input("filter-category", "value"),
    Input("filter-region", "value"),
    Input("filter-payment", "value"),
)
def update_overview(start_date, end_date, categories, regions, payments):
    df = filter_df(start_date, end_date, categories, regions, payments)
    if df.empty:
        return dbc.Alert("Нет данных под выбранные фильтры", color="warning")

    key_plots = ["p05_revenue_line", "p04_revenue_by_category", "p07_payment_donut",
                 "p10_weekday_category_heatmap"]
    specs = [spec for spec in PLOTLY_PLOTS if spec.key in key_plots]
    highlights = html.Ul([html.Li(safe_insight(spec, df)) for spec in specs], className="mb-0")
    return [
        dbc.Alert([html.B("Ключевые выводы"), highlights], color="info", class_name="mb-4"),
        dbc.Row([plotly_card(spec, df) for spec in specs]),
    ]


@app.callback(
    Output("plotly-tab-content", "children"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
    Input("filter-category", "value"),
    Input("filter-region", "value"),
    Input("filter-payment", "value"),
)
def update_plotly_tab(start_date, end_date, categories, regions, payments):
    df = filter_df(start_date, end_date, categories, regions, payments)
    return dbc.Row(build_plotly_tab(df))


@app.callback(
    Output("seaborn-tab-content", "children"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
    Input("filter-category", "value"),
    Input("filter-region", "value"),
    Input("filter-payment", "value"),
)
def update_seaborn_tab(start_date, end_date, categories, regions, payments):
    df = filter_df(start_date, end_date, categories, regions, payments)
    signature = filter_signature(start_date, end_date, categories, regions, payments)
    return dbc.Row(build_seaborn_tab(df, signature))


@app.callback(
    Output("data-tab-content", "children"),
    Input("filter-dates", "start_date"),
    Input("filter-dates", "end_date"),
    Input("filter-category", "value"),
    Input("filter-region", "value"),
    Input("filter-payment", "value"),
)
def update_data_tab(start_date, end_date, categories, regions, payments):
    df = filter_df(start_date, end_date, categories, regions, payments)
    return build_data_tab(df)


@app.callback(
    Output("filter-dates", "start_date"),
    Output("filter-dates", "end_date"),
    Output("filter-category", "value"),
    Output("filter-region", "value"),
    Output("filter-payment", "value"),
    Input("btn-reset", "n_clicks"),
    prevent_initial_call=True,
)
def reset_filters(_clicks):
    return DATE_MIN, DATE_MAX, [], [], []


if __name__ == "__main__":
    debug = os.getenv("DASH_DEBUG", "0") == "1"
    print("Dash запущен: http://127.0.0.1:8050")
    app.run(debug=debug, host="127.0.0.1", port=8050)
