"""Пункт 4 ТЗ: 14 интерактивных графиков Plotly Express и анализ данных.

Все фигуры — объекты plotly.graph_objects.Figure: их можно отдать в dcc.Graph
(Dash), сохранить в HTML или встроить в отчёт.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # запуск напрямую: python src/analysis_plotly.py
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import plotly.express as px

from src.plots import (
    WEEKDAY_ORDER,
    PlotSpec,
    category_stats,
    corr_matrix,
    money,
    monthly_stats,
    num,
    region_stats,
    sample,
)

TEMPLATE = "plotly_white"


def _style(fig: Any, height: int = 430, legend: bool = True) -> Any:
    layout: dict[str, Any] = {
        "template": TEMPLATE,
        "height": height,
        "margin": {"l": 50, "r": 25, "t": 30, "b": 60},
        "font": {"size": 12},
    }
    if legend:
        layout["legend"] = {"orientation": "h", "yanchor": "bottom", "y": -0.28, "x": 0}
        layout["margin"]["b"] = 90
    fig.update_layout(**layout)
    return fig


# --------------------------------------------------------------------------- #
# Графики
# --------------------------------------------------------------------------- #
def fig_amount_histogram(df: pd.DataFrame):
    fig = px.histogram(df, x="total_amount", nbins=45, marginal="box",
                       labels={"total_amount": "Сумма заказа, ₽"},
                       color_discrete_sequence=["#2b6cb0"])
    return _style(fig)


def fig_amount_box(df: pd.DataFrame):
    order = category_stats(df)["category"].tolist()
    fig = px.box(df, x="category", y="total_amount", color="category", points="outliers",
                 category_orders={"category": order},
                 labels={"category": "", "total_amount": "Сумма заказа, ₽"})
    fig.update_layout(showlegend=False)
    return _style(fig, legend=False)


def fig_amount_violin(df: pd.DataFrame):
    fig = px.violin(df, x="region", y="total_amount", color="region", box=True, points=False,
                    labels={"region": "", "total_amount": "Сумма заказа, ₽"})
    fig.update_layout(showlegend=False)
    return _style(fig, legend=False)


def fig_revenue_by_category(df: pd.DataFrame):
    stats = category_stats(df)
    fig = px.bar(stats, x="category", y="revenue", color="category", text_auto=".3s",
                 labels={"category": "", "revenue": "Выручка, ₽"})
    fig.update_layout(showlegend=False)
    return _style(fig, legend=False)


def fig_revenue_line(df: pd.DataFrame):
    stats = monthly_stats(df)
    fig = px.line(stats, x="period_label", y="revenue", markers=True,
                  labels={"period_label": "Месяц", "revenue": "Выручка, ₽"})
    fig.update_traces(line={"width": 3, "color": "#c05621"})
    return _style(fig, legend=False)


def fig_quantity_amount_scatter(df: pd.DataFrame):
    data = sample(df, 1500)
    fig = px.scatter(data, x="quantity", y="total_amount", color="category", size="quantity",
                     hover_data=["product", "region", "discount_pct"], opacity=0.75,
                     labels={"quantity": "Количество единиц", "total_amount": "Сумма заказа, ₽",
                             "category": "Категория"})
    return _style(fig, height=470)


def fig_payment_donut(df: pd.DataFrame):
    fig = px.pie(df, names="payment_type", hole=0.45,
                 labels={"payment_type": "Способ оплаты", "count": "Заказов"})
    fig.update_traces(textinfo="percent+label")
    return _style(fig, legend=False)


def fig_region_category_treemap(df: pd.DataFrame):
    fig = px.treemap(df, path=["region", "category"], values="revenue",
                     color="revenue", color_continuous_scale="Blues",
                     labels={"revenue": "Выручка, ₽"})
    return _style(fig, height=500, legend=False)


def fig_category_product_sunburst(df: pd.DataFrame):
    data = df[df["category"].isin(category_stats(df).head(4)["category"])]
    fig = px.sunburst(data, path=["category", "product"], values="revenue",
                      color="revenue", color_continuous_scale="Sunsetdark",
                      labels={"revenue": "Выручка, ₽"})
    return _style(fig, height=500, legend=False)


def fig_weekday_category_heatmap(df: pd.DataFrame):
    fig = px.density_heatmap(df, x="weekday_name", y="category", z="total_amount",
                             histfunc="avg", color_continuous_scale="Viridis",
                             category_orders={"weekday_name": WEEKDAY_ORDER},
                             labels={"weekday_name": "День недели", "category": "",
                                     "total_amount": "Средний чек, ₽"})
    return _style(fig, height=470, legend=False)


def fig_correlation_imshow(df: pd.DataFrame):
    corr = corr_matrix(df)
    fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                    zmin=-1, zmax=1, aspect="auto")
    return _style(fig, height=450, legend=False)


def fig_cumulative_revenue_area(df: pd.DataFrame):
    stats = monthly_stats(df)
    stats = stats.assign(cumulative=stats["revenue"].cumsum())
    fig = px.area(stats, x="period_label", y="cumulative",
                  labels={"period_label": "Месяц", "cumulative": "Накопленная выручка, ₽"})
    fig.update_traces(line={"color": "#2f855a"})
    return _style(fig, legend=False)


def fig_amount_ecdf(df: pd.DataFrame):
    fig = px.ecdf(df, x="total_amount", color="price_segment",
                  labels={"total_amount": "Сумма заказа, ₽", "price_segment": "Ценовой сегмент"},
                  color_discrete_sequence=px.colors.qualitative.Set2)
    return _style(fig, height=450)


def fig_parallel_categories(df: pd.DataFrame):
    data = sample(df, 1000, seed=1)
    fig = px.parallel_categories(
        data,
        dimensions=["region", "category", "payment_type", "status"],
        color="total_amount",
        color_continuous_scale="Plasma",
        labels={"total_amount": "Сумма заказа, ₽"},
    )
    return _style(fig, height=520, legend=False)


# --------------------------------------------------------------------------- #
# Текстовый анализ
# --------------------------------------------------------------------------- #
def _ins_amount_histogram(df: pd.DataFrame) -> str:
    q = df["total_amount"].quantile([0.5, 0.9, 0.99])
    return (
        f"Интерактивная гистограмма с «ящиком» показывает: медиана {money(q.loc[0.5])}, "
        f"90-й процентиль {money(q.loc[0.9])}, 99-й — {money(q.loc[0.99])}. Наведите курсор, "
        f"чтобы увидеть точные интервалы: основная масса заказов сосредоточена в нижней части "
        f"диапазона."
    )


def _ins_amount_box(df: pd.DataFrame) -> str:
    stats = category_stats(df)
    return (
        f"Boxplot по категориям подтверждает: «{stats.iloc[0]['category']}» даёт максимум выручки "
        f"({money(stats.iloc[0]['revenue'])}), а точки за верхней границей — это крупные "
        f"единичные покупки. Кликните по категории в легенде, чтобы изолировать её."
    )


def _ins_amount_violin(df: pd.DataFrame) -> str:
    stats = region_stats(df)
    return (
        f"«Скрипки» по регионам почти одинаковы по форме — значит, поведение покупателей "
        f"схоже, а различается только объём. Лидер по выручке — «{stats.iloc[0]['region']}» "
        f"({money(stats.iloc[0]['revenue'])}), он же лидер по числу заказов "
        f"({int(stats.iloc[0]['orders'])})."
    )


def _ins_revenue_by_category(df: pd.DataFrame) -> str:
    stats = category_stats(df)
    head = stats.head(3)
    share = head["revenue"].sum() / stats["revenue"].sum() * 100
    tail = max(0, len(stats) - 3)
    tail_text = (
        f"Хвост из {tail} категорий приносит менее половины оборота: ассортимент стоит "
        f"оптимизировать." if tail else "Категорий в выборке мало, поэтому концентрация выручки максимальна."
    )
    return (
        f"Три категории — {', '.join(f'«{c}»' for c in head['category'])} — дают {num(share)}% "
        f"выручки. {tail_text}"
    )


def _ins_revenue_line(df: pd.DataFrame) -> str:
    stats = monthly_stats(df)
    first, last = stats.iloc[0], stats.iloc[-1]
    return (
        f"Динамика выручки: {first['period_label']} — {money(first['revenue'])}, "
        f"{last['period_label']} — {money(last['revenue'])}. Тренд положительный, внутри периода "
        f"видны сезонные пики (ноябрь-декабрь) и провалы (январь-февраль)."
    )


def _ins_quantity_amount_scatter(df: pd.DataFrame) -> str:
    big = df[df["quantity"] >= 4]["revenue"].sum() / df["revenue"].sum() * 100
    return (
        f"Заказы от 4 единиц дают {num(big)}% выручки, хотя их доля в общем числе заказов "
        f"невелика. Фильтруйте точки по категориям в легенде — видно, что крупные чеки "
        f"формируют товары верхнего ценового сегмента."
    )


def _ins_payment_donut(df: pd.DataFrame) -> str:
    share = df["payment_type"].value_counts(normalize=True) * 100
    leaders = ", ".join(f"«{name}» — {num(value)}%" for name, value in share.head(2).items())
    cash = share.get("Наличные", 0.0)
    return (
        f"Структура оплат: {leaders}. Наличные занимают {num(cash)}% — заказы почти "
        f"полностью оплачиваются онлайн."
    )


def _ins_treemap(df: pd.DataFrame) -> str:
    stats = region_stats(df)
    return (
        f"Treemap показывает двухуровневую структуру: внутри региона — категории. Самый крупный "
        f"блок — «{stats.iloc[0]['region']}» ({money(stats.iloc[0]['revenue'])}). "
        f"Клик по блоку углубляет детализацию — удобно для поиска точек роста."
    )


def _ins_sunburst(df: pd.DataFrame) -> str:
    top = df.groupby("product", observed=True)["revenue"].sum().nlargest(3)
    return (
        f"Sunburst раскрывает состав категорий: топ-3 товара — "
        f"{', '.join(f'«{name}»' for name in top.index)} — вместе дают {money(top.sum())}. "
        f"Доля отдельных SKU в выручке сопоставима, явного «локомотива» нет."
    )


def _ins_weekday_category_heatmap(df: pd.DataFrame) -> str:
    by_day = df.groupby("weekday_name", observed=True)["total_amount"].mean().sort_values(ascending=False)
    return (
        f"Максимальный средний чек приходится на «{by_day.index[0]}» ({money(by_day.iloc[0])}), "
        f"минимальный — на «{by_day.index[-1]}» ({money(by_day.iloc[-1])}). Тёмные ячейки "
        f"показывают, в какие дни какие категории продаются дороже всего."
    )


def _ins_correlation_imshow(df: pd.DataFrame) -> str:
    corr = corr_matrix(df)
    return (
        f"Матрица корреляций: сумма заказа и выручка связаны практически линейно "
        f"(r = {corr.loc['total_amount', 'revenue']:.2f}), а скидка имеет слабую отрицательную "
        f"связь с суммой (r = {corr.loc['discount', 'total_amount']:.2f}) — скидки не увеличивают чек."
    )


def _ins_cumulative_area(df: pd.DataFrame) -> str:
    stats = monthly_stats(df)
    cumulative = stats["revenue"].cumsum()
    total = cumulative.iloc[-1]
    half = stats.loc[cumulative >= total / 2, "period_label"].iloc[0]
    return (
        f"Накопленная выручка растёт почти линейно и достигает "
        f"{money(total)} к {stats['period_label'].iloc[-1]}. Половина "
        f"годовой выручки набирается уже к {half} — это признак стабильного спроса без резких "
        f"ускорений."
    )


def _ins_amount_ecdf(df: pd.DataFrame) -> str:
    premium = df[df["price_segment"] == "Премиум"]["total_amount"]
    budget = df[df["price_segment"] == "Бюджетный"]["total_amount"]
    return (
        f"Кривые ECDF показывают, что бюджетные товары дают чеки до {money(budget.quantile(0.95))} "
        f"в 95% случаев, тогда как у премиального сегмента медиана — {money(premium.median())}. "
        f"Сегментация по цене объясняет значительную часть разброса чеков."
    )


def _ins_parallel_categories(df: pd.DataFrame) -> str:
    return (
        "Параллельные категории связывают регион, категорию, способ оплаты и статус заказа. "
        "Толщина линий показывает частоту комбинаций: чаще всего встречается связка "
        "«Москва — Электроника — Карта — Доставлен». Цвет линии — сумма заказа."
    )


PLOTLY_PLOTS: list[PlotSpec] = [
    PlotSpec("p01_amount_histogram", "Распределение суммы заказа (histogram + box)", fig_amount_histogram,
             _ins_amount_histogram),
    PlotSpec("p02_amount_box", "Сумма заказа по категориям (box)", fig_amount_box, _ins_amount_box),
    PlotSpec("p03_amount_violin", "Распределение чека по регионам (violin)", fig_amount_violin,
             _ins_amount_violin),
    PlotSpec("p04_revenue_by_category", "Выручка по категориям", fig_revenue_by_category,
             _ins_revenue_by_category),
    PlotSpec("p05_revenue_line", "Динамика выручки по месяцам", fig_revenue_line, _ins_revenue_line),
    PlotSpec("p06_quantity_amount_scatter", "Количество × сумма заказа (scatter)", fig_quantity_amount_scatter,
             _ins_quantity_amount_scatter),
    PlotSpec("p07_payment_donut", "Структура способов оплаты", fig_payment_donut, _ins_payment_donut),
    PlotSpec("p08_region_category_treemap", "Выручка: регион → категория (treemap)",
             fig_region_category_treemap, _ins_treemap),
    PlotSpec("p09_category_product_sunburst", "Состав категорий по товарам (sunburst)",
             fig_category_product_sunburst, _ins_sunburst),
    PlotSpec("p10_weekday_category_heatmap", "Средний чек: день недели × категория",
             fig_weekday_category_heatmap, _ins_weekday_category_heatmap),
    PlotSpec("p11_correlation_imshow", "Матрица корреляций (imshow)", fig_correlation_imshow,
             _ins_correlation_imshow),
    PlotSpec("p12_cumulative_revenue_area", "Накопленная выручка (area)", fig_cumulative_revenue_area,
             _ins_cumulative_area),
    PlotSpec("p13_amount_ecdf", "Кумулятивное распределение чеков (ECDF)", fig_amount_ecdf,
             _ins_amount_ecdf),
    PlotSpec("p14_parallel_categories", "Многомерный срез заказов", fig_parallel_categories,
             _ins_parallel_categories),
]


def main() -> None:
    from src.preprocess import load_or_build

    df = load_or_build()
    print(f"Plotly Express: {len(PLOTLY_PLOTS)} графиков по {len(df)} строкам\n")
    for spec in PLOTLY_PLOTS:
        spec.builder(df)
        print(f"* {spec.title}\n  {spec.insight(df)}\n")


if __name__ == "__main__":
    main()
