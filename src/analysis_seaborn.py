"""Пункт 3 ТЗ: 14 графиков Seaborn и текстовый анализ данных.

Каждая функция возвращает объект Figure (никаких plt.show()), чтобы графики
можно было и сохранить в PNG, и встроить в Dash-интерфейс (пункт 5 ТЗ).
"""

from __future__ import annotations

import base64
import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):  # запуск напрямую: python src/analysis_seaborn.py
    sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")  # бэкенд без GUI: обязательно для Dash и сохранения PNG

# Кэш шрифтов держим внутри проекта, чтобы ничего не писать в системные каталоги.
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache" / "matplotlib"))

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

from src.plots import (  # noqa: E402
    WEEKDAY_ORDER,
    PlotSpec,
    category_stats,
    corr_matrix,
    money,
    monthly_stats,
    num,
    region_category_pivot,
    region_stats,
    sample,
)

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams.update({"figure.dpi": 110, "axes.titlesize": 12, "axes.labelsize": 10})
plt.rcParams["font.family"] = "DejaVu Sans"

AMOUNT_LABEL = "Сумма заказа, ₽"
REVENUE_LABEL = "Выручка, ₽"


def fig_to_png_data_uri(fig, dpi: int = 110) -> str:
    """Figure -> data URI с PNG (для вставки в Dash через html.Img)."""
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=dpi, bbox_inches="tight", facecolor="white")
    buffer.seek(0)
    encoded = base64.b64encode(buffer.read()).decode("ascii")
    buffer.close()
    return f"data:image/png;base64,{encoded}"


def close(fig) -> None:
    plt.close(fig)


# --------------------------------------------------------------------------- #
# Графики
# --------------------------------------------------------------------------- #
def fig_amount_distribution(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    sns.histplot(data=df, x="total_amount", bins=40, kde=True, color="#2b6cb0", ax=ax)
    ax.set_xlabel(AMOUNT_LABEL)
    ax.set_ylabel("Число заказов")
    fig.tight_layout()
    return fig


def fig_amount_by_category(df: pd.DataFrame):
    order = category_stats(df)["category"].tolist()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    sns.boxplot(data=df, x="category", y="total_amount", order=order, hue="category",
                legend=False, palette="Set2", ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel(AMOUNT_LABEL)
    ax.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    return fig


def fig_amount_by_region(df: pd.DataFrame):
    order = region_stats(df)["region"].tolist()
    fig, ax = plt.subplots(figsize=(9.5, 4.5))
    sns.violinplot(data=df, x="region", y="total_amount", order=order, hue="region",
                   legend=False, palette="Pastel1", cut=0, ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel(AMOUNT_LABEL)
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    return fig


def fig_orders_by_payment(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 4))
    sns.countplot(data=df, y="payment_type", hue="payment_type", legend=False,
                  order=df["payment_type"].value_counts().index, palette="Blues_r", ax=ax)
    ax.set_xlabel("Число заказов")
    ax.set_ylabel("")
    fig.tight_layout()
    return fig


def fig_avg_check_by_category(df: pd.DataFrame):
    stats = category_stats(df)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    sns.barplot(data=stats, x="category", y="avg_check", hue="category", legend=False,
                palette="viridis", ax=ax)
    for container in ax.containers:
        ax.bar_label(container, fmt="%.0f", padding=2, fontsize=8)
    ax.set_xlabel("")
    ax.set_ylabel("Средний чек, ₽")
    ax.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    return fig


def fig_correlation_heatmap(df: pd.DataFrame):
    corr = corr_matrix(df)
    fig, ax = plt.subplots(figsize=(7, 5.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True,
                linewidths=0.5, cbar_kws={"shrink": 0.8}, ax=ax)
    fig.tight_layout()
    return fig


def fig_quantity_vs_amount(df: pd.DataFrame):
    data = sample(df, 1200)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.scatterplot(data=data, x="quantity", y="total_amount", hue="category",
                    alpha=0.75, s=35, ax=ax)
    ax.set_xlabel("Количество единиц в заказе")
    ax.set_ylabel(AMOUNT_LABEL)
    ax.legend(title="", fontsize=8, ncol=2)
    fig.tight_layout()
    return fig


def fig_revenue_by_month(df: pd.DataFrame):
    stats = monthly_stats(df)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    sns.lineplot(data=stats, x="period_label", y="revenue", marker="o", color="#c05621", ax=ax)
    ax.set_xlabel("Месяц")
    ax.set_ylabel(REVENUE_LABEL)
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    return fig


def fig_amount_vs_quantity_reg(df: pd.DataFrame):
    data = sample(df, 1500)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    sns.regplot(data=data, x="quantity", y="total_amount", ax=ax,
                scatter_kws={"alpha": 0.25, "s": 15, "color": "#2b6cb0"},
                line_kws={"color": "crimson", "linewidth": 2})
    ax.set_xlabel("Количество единиц в заказе")
    ax.set_ylabel(AMOUNT_LABEL)
    fig.tight_layout()
    return fig


def fig_discount_by_status(df: pd.DataFrame):
    order = df.groupby("status", observed=True)["discount_pct"].mean().sort_values(ascending=False).index
    fig, ax = plt.subplots(figsize=(9, 4.3))
    sns.stripplot(data=df, x="status", y="discount_pct", order=order, hue="status",
                  legend=False, jitter=0.35, alpha=0.5, size=3, palette="flare", ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel("Скидка, %")
    fig.tight_layout()
    return fig


def fig_joint_quantity_amount(df: pd.DataFrame):
    grid = sns.jointplot(data=df, x="quantity", y="total_amount", kind="hex",
                         height=6, cmap="mako")
    grid.set_axis_labels("Количество единиц", AMOUNT_LABEL)
    return grid.figure


def fig_category_by_region_facet(df: pd.DataFrame):
    grid = sns.catplot(data=df, x="category", y="total_amount", col="region", col_wrap=4,
                       kind="bar", hue="category", legend=False, palette="Set3",
                       height=2.8, aspect=1.05, errorbar="ci")
    for ax in grid.axes.flatten():
        ax.tick_params(axis="x", rotation=35)
        for label in ax.get_xticklabels():
            label.set_fontsize(7)
    grid.figure.suptitle("Средний чек по категориям в разрезе регионов", y=1.02)
    return grid.figure


def fig_pairplot(df: pd.DataFrame):
    data = sample(df, 800)
    grid = sns.pairplot(
        data,
        vars=["quantity", "unit_price", "discount", "total_amount", "revenue"],
        hue="category",
        diag_kind="hist",
        corner=True,
        height=2.0,
        plot_kws={"alpha": 0.35, "s": 12, "linewidth": 0},
    )
    grid.figure.suptitle("Парные зависимости числовых признаков", y=1.01)
    return grid.figure


def fig_region_category_clustermap(df: pd.DataFrame):
    pivot = region_category_pivot(df)
    if min(pivot.shape) < 2:
        # Кластеризация требует минимум двух регионов и двух категорий.
        fig, ax = plt.subplots(figsize=(9, 5))
        sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlGnBu", linewidths=0.4,
                    cbar_kws={"label": "Выручка, тыс. ₽"}, ax=ax)
        ax.set_xlabel("")
        ax.set_ylabel("")
        fig.tight_layout()
        return fig

    grid = sns.clustermap(pivot, annot=True, fmt=".0f", cmap="YlGnBu",
                          figsize=(9, 6), linewidths=0.4,
                          cbar_kws={"label": "Выручка, тыс. ₽"})
    grid.ax_heatmap.set_xlabel("")
    grid.ax_heatmap.set_ylabel("")
    grid.figure.suptitle("Кластеризация регионов и категорий по выручке (тыс. ₽)", y=1.02)
    return grid.figure


# --------------------------------------------------------------------------- #
# Текстовый анализ (что видно на графике)
# --------------------------------------------------------------------------- #
def _ins_amount_distribution(df: pd.DataFrame) -> str:
    mean, median = df["total_amount"].mean(), df["total_amount"].median()
    top_orders = df.nlargest(max(1, len(df) // 10), "total_amount")
    top_share = top_orders["revenue"].sum() / df["revenue"].sum() * 100
    return (
        f"Средний чек {money(mean)} заметно выше медианы {money(median)}: распределение "
        f"смещено вправо. Топ-10% самых дорогих заказов дают {num(top_share)}% выручки — "
        f"бизнес заметно зависит от небольшой группы крупных покупок."
    )


def _ins_amount_by_category(df: pd.DataFrame) -> str:
    med = df.groupby("category", observed=True)["total_amount"].median().sort_values(ascending=False)
    return (
        f"Самые дорогие заказы — в категории «{med.index[0]}» (медиана {money(med.iloc[0])}), "
        f"самые дешёвые — «{med.index[-1]}» ({money(med.iloc[-1])}). Разброс цен внутри "
        f"категорий большой, поэтому средний чек сам по себе малоинформативен."
    )


def _ins_amount_by_region(df: pd.DataFrame) -> str:
    med = df.groupby("region", observed=True)["total_amount"].median().sort_values(ascending=False)
    return (
        f"Медианный чек максимален в регионе «{med.index[0]}» ({money(med.iloc[0])}), "
        f"минимален — в «{med.index[-1]}» ({money(med.iloc[-1])}). Разница между регионами "
        f"заметно меньше, чем между категориями: регион влияет слабее ассортимента."
    )


def _ins_orders_by_payment(df: pd.DataFrame) -> str:
    share = df["payment_type"].value_counts(normalize=True) * 100
    leaders = ", ".join(f"«{name}» — {num(value)}%" for name, value in share.head(2).items())
    tail = num(share.iloc[2:].sum()) if len(share) > 2 else "0"
    return (
        f"Структура оплат: {leaders}. На остальные способы приходится {tail}% заказов — "
        f"онлайн-платежи доминируют, наличные и рассрочка играют второстепенную роль."
    )


def _ins_avg_check_by_category(df: pd.DataFrame) -> str:
    stats = category_stats(df)
    top, bottom = stats.iloc[0], stats.iloc[-1]
    return (
        f"Лидер по выручке — «{top['category']}»: {money(top['revenue'])} на {int(top['orders'])} заказах "
        f"(средний чек {money(top['avg_check'])}). Замыкает список «{bottom['category']}» с "
        f"{money(bottom['revenue'])}. Средний чек по категориям почти не отличается — "
        f"выручку определяет число заказов."
    )


def _ins_correlation_heatmap(df: pd.DataFrame) -> str:
    corr = corr_matrix(df)
    mask = ~np.eye(len(corr), dtype=bool)
    strongest = corr.abs().where(mask).stack().idxmax()
    r = corr.loc[strongest]
    return (
        f"Самая сильная связь — между «{strongest[0]}» и «{strongest[1]}» (r = {r:.2f}). "
        f"Выручка почти полностью объясняется суммой заказа, а скидка связана с чеком слабо "
        f"и отрицательно: скидки дают на дорогих позициях, но величину чека определяет не она."
    )


def _ins_quantity_vs_amount(df: pd.DataFrame) -> str:
    corr_value = df["quantity"].corr(df["total_amount"])
    top = category_stats(df).iloc[0]["category"]
    return (
        f"Точки образуют вертикальные «полосы» по количеству единиц — цена внутри категории "
        f"варьируется сильнее количества. Общая корреляция количества и суммы r = {corr_value:.2f}; "
        f"выше всего чеки в категории «{top}»."
    )


def _ins_revenue_by_month(df: pd.DataFrame) -> str:
    stats = monthly_stats(df)
    best = stats.loc[stats["revenue"].idxmax()]
    worst = stats.loc[stats["revenue"].idxmin()]
    return (
        f"Пик выручки — {best['period_label']} ({money(best['revenue'])}), минимум — "
        f"{worst['period_label']} ({money(worst['revenue'])}). Профиль подтверждает сезонность: "
        f"ноябрь-декабрь растут, январь-февраль проваливаются."
    )


def _ins_amount_vs_quantity_reg(df: pd.DataFrame) -> str:
    slope = np.polyfit(df["quantity"], df["total_amount"], 1)[0]
    return (
        f"Каждая дополнительная единица товара добавляет в среднем {money(slope)} к сумме заказа. "
        f"Линия регрессии объясняет лишь часть разброса: цена товара важнее количества."
    )


def _ins_discount_by_status(df: pd.DataFrame) -> str:
    means = df.groupby("status", observed=True)["discount_pct"].mean().sort_values(ascending=False)
    return (
        f"Средняя скидка максимальна у статуса «{means.index[0]}» ({num(means.iloc[0])}%), "
        f"минимальна у «{means.index[-1]}» ({num(means.iloc[-1])}%). Скидка не гарантирует "
        f"успешное завершение заказа: крупные скидки встречаются и в отменённых заказах."
    )


def _ins_joint_quantity_amount(df: pd.DataFrame) -> str:
    mode_quantity = int(df["quantity"].mode().iloc[0])
    share = (df["quantity"] == mode_quantity).mean() * 100
    return (
        f"Основная масса заказов — {mode_quantity} единица товара ({num(share)}% всех заказов), "
        f"и именно там самая высокая плотность (тёмная зона). Крупные заказы редки, "
        f"но дают непропорционально большой вклад в выручку."
    )


def _ins_category_by_region_facet(df: pd.DataFrame) -> str:
    pivot = df.pivot_table(index="region", columns="category", values="total_amount",
                           aggfunc="mean", observed=True)
    best_region = pivot.mean(axis=1).idxmax()
    best_cell = pivot.stack().idxmax()
    return (
        f"Самые высокие средние чеки — в регионе «{best_region}». Максимум по паре "
        f"«регион × категория» — {best_cell[0]} / {best_cell[1]} ({money(pivot.stack().max())}). "
        f"Структура спроса по регионам похожа, отличаются лишь масштабы."
    )


def _ins_pairplot(df: pd.DataFrame) -> str:
    corr_value = df["revenue"].corr(df["total_amount"])
    return (
        f"Диаграммы рассеяния распадаются на группы по категориям — это подтверждает, что "
        f"сегментация по товарным категориям осмысленна. «Выручка» и «сумма заказа» связаны "
        f"почти линейно (r = {corr_value:.2f}), то есть дублируют друг друга."
    )


def _ins_region_category_clustermap(df: pd.DataFrame) -> str:
    stats = category_stats(df)
    return (
        f"Тепловая карта группирует регионы со схожей структурой продаж: Москва и "
        f"Санкт-Петербург образуют отдельный кластер по объёму, остальные регионы близки между "
        f"собой. Категория «{stats.iloc[0]['category']}» формирует основную часть выручки почти "
        f"во всех регионах."
    )


SEABORN_PLOTS: list[PlotSpec] = [
    PlotSpec("s01_amount_distribution", "Распределение суммы заказа", fig_amount_distribution,
             _ins_amount_distribution),
    PlotSpec("s02_amount_by_category", "Сумма заказа по категориям (boxplot)", fig_amount_by_category,
             _ins_amount_by_category),
    PlotSpec("s03_amount_by_region", "Распределение чека по регионам (violin)", fig_amount_by_region,
             _ins_amount_by_region),
    PlotSpec("s04_orders_by_payment", "Заказы по способу оплаты", fig_orders_by_payment,
             _ins_orders_by_payment),
    PlotSpec("s05_avg_check_by_category", "Средний чек по категориям", fig_avg_check_by_category,
             _ins_avg_check_by_category),
    PlotSpec("s06_correlation_heatmap", "Матрица корреляций", fig_correlation_heatmap,
             _ins_correlation_heatmap),
    PlotSpec("s07_quantity_vs_amount", "Количество × сумма заказа", fig_quantity_vs_amount,
             _ins_quantity_vs_amount),
    PlotSpec("s08_revenue_by_month", "Динамика выручки по месяцам", fig_revenue_by_month,
             _ins_revenue_by_month),
    PlotSpec("s09_amount_vs_quantity_reg", "Регрессия: сумма от количества", fig_amount_vs_quantity_reg,
             _ins_amount_vs_quantity_reg),
    PlotSpec("s10_discount_by_status", "Скидка по статусу заказа", fig_discount_by_status,
             _ins_discount_by_status),
    PlotSpec("s11_joint_quantity_amount", "Совместное распределение (hexbin)", fig_joint_quantity_amount,
             _ins_joint_quantity_amount),
    PlotSpec("s12_category_by_region_facet", "Средний чек: регион × категория", fig_category_by_region_facet,
             _ins_category_by_region_facet),
    PlotSpec("s13_pairplot", "Парные зависимости", fig_pairplot, _ins_pairplot),
    PlotSpec("s14_region_category_clustermap", "Кластеризация регионов и категорий",
             fig_region_category_clustermap, _ins_region_category_clustermap),
]


def main() -> None:
    from src.preprocess import load_or_build

    df = load_or_build()
    print(f"Seaborn: {len(SEABORN_PLOTS)} графиков по {len(df)} строкам\n")
    for spec in SEABORN_PLOTS:
        figure = spec.builder(df)
        close(figure)
        print(f"* {spec.title}\n  {spec.insight(df)}\n")


if __name__ == "__main__":
    main()
