"""Сбор статистик по очищенному DataFrame для текста отчёта."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.plots import category_stats, monthly_stats, region_stats  # noqa: E402
from src.preprocess import load_or_build  # noqa: E402

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)

df = load_or_build()
lines: list[str] = []


def add(title: str, block: str) -> None:
    lines.append(f"### {title}")
    lines.append(block)
    lines.append("")


add("describe", df[["quantity", "unit_price", "discount", "total_amount", "revenue"]].describe().round(2).to_string())
add("категории", category_stats(df).round(1).to_string(index=False))
add("регионы", region_stats(df).round(1).to_string(index=False))
add("месяцы", monthly_stats(df).round(0).to_string(index=False))
add("оплата, %", (df["payment_type"].value_counts(normalize=True) * 100).round(1).to_string())
add("статусы, %", (df["status"].value_counts(normalize=True) * 100).round(1).to_string())
add(
    "ценовые сегменты",
    df.groupby("price_segment", observed=True)
    .agg(orders=("order_id", "count"), revenue=("revenue", "sum"), avg_check=("total_amount", "mean"))
    .round(0)
    .to_string(),
)
add(
    "скидки",
    df.groupby("has_discount", observed=True)
    .agg(orders=("order_id", "count"), avg_check=("total_amount", "mean"), revenue=("revenue", "sum"))
    .round(0)
    .to_string(),
)
add(
    "топ-10 товаров",
    df.groupby("product", observed=True)
    .agg(orders=("order_id", "count"), revenue=("revenue", "sum"))
    .sort_values("revenue", ascending=False)
    .head(10)
    .round(0)
    .to_string(),
)
add(
    "дни недели",
    df.groupby("weekday_name", observed=True)
    .agg(orders=("order_id", "count"), revenue=("revenue", "sum"), avg_check=("total_amount", "mean"))
    .round(0)
    .to_string(),
)

counts = df["customer_name"].value_counts()
add(
    "клиенты",
    f"уникальных клиентов: {df['customer_name'].nunique()}\n"
    f"максимум заказов у одного клиента: {counts.max()}\n"
    f"доля клиентов с одним заказом: {(counts == 1).mean() * 100:.1f}%\n"
    f"среднее число заказов на клиента: {counts.mean():.2f}",
)

add(
    "корреляции",
    df[["quantity", "unit_price", "discount", "total_amount", "revenue"]].corr().round(3).to_string(),
)
add(
    "регион x категория (средний чек)",
    df.pivot_table(index="region", columns="category", values="total_amount", aggfunc="mean", observed=True)
    .round(0)
    .to_string(),
)
add(
    "кварталы",
    df.groupby(["year", "quarter"], observed=True)
    .agg(orders=("order_id", "count"), revenue=("revenue", "sum"))
    .round(0)
    .to_string(),
)

out = ROOT / "reports" / "stats_dump.txt"
out.write_text("\n".join(lines), encoding="utf-8")
print(f"Готово: {out} ({len(lines)} строк)")
