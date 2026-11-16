"""Общие описания графиков и переиспользуемые агрегаты для Seaborn и Plotly."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import pandas as pd

WEEKDAY_ORDER = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]


@dataclass(frozen=True)
class PlotSpec:
    """Описание одного графика: как построить и что из него следует."""

    key: str
    title: str
    builder: Callable[[pd.DataFrame], Any]
    insight: Callable[[pd.DataFrame], str]


def money(value: float) -> str:
    return f"{value:,.0f}".replace(",", " ") + " ₽"


def num(value: float, digits: int = 1) -> str:
    return f"{value:,.{digits}f}".replace(",", " ")


def monthly_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Выручка, число заказов и средний чек по месяцам."""
    tmp = df.assign(period=df["order_date"].dt.to_period("M").dt.to_timestamp())
    grouped = (
        tmp.groupby("period", as_index=False)
        .agg(revenue=("revenue", "sum"), orders=("order_id", "count"), avg_check=("total_amount", "mean"))
        .sort_values("period")
    )
    grouped["period_label"] = grouped["period"].dt.strftime("%m.%Y")
    return grouped


def category_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Выручка, число заказов и средний чек по категориям."""
    return (
        df.groupby("category", observed=True)
        .agg(revenue=("revenue", "sum"), orders=("order_id", "count"), avg_check=("total_amount", "mean"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )


def region_stats(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("region", observed=True)
        .agg(revenue=("revenue", "sum"), orders=("order_id", "count"), avg_check=("total_amount", "mean"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )


def corr_matrix(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in ["quantity", "unit_price", "discount", "total_amount", "revenue"] if c in df.columns]
    return df[cols].corr(numeric_only=True)


def region_category_pivot(df: pd.DataFrame) -> pd.DataFrame:
    """Матрица «регион × категория» по выручке (в тыс. ₽)."""
    pivot = df.pivot_table(
        index="region", columns="category", values="revenue", aggfunc="sum", fill_value=0, observed=True
    )
    return pivot / 1000.0


def sample(df: pd.DataFrame, n: int, seed: int = 0) -> pd.DataFrame:
    """Уменьшает выборку для «тяжёлых» графиков, сохраняя воспроизводимость."""
    return df.sample(n=min(n, len(df)), random_state=seed) if len(df) > n else df.copy()
