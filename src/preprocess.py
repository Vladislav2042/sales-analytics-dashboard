"""Пункт 2 ТЗ: предварительная обработка данных средствами pandas.

Пайплайн: нормализация текста -> пропуски -> дубликаты -> типы ->
аномалии -> новые признаки. Каждый шаг фиксируется в отчёте (сколько
строк затронуто), отчёт сохраняется в data/preprocess_report.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # запуск напрямую: python src/preprocess.py
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from src.config import DATA_DIR, ensure_dirs
from src.plots import WEEKDAY_ORDER

CLEAN_PATH = DATA_DIR / "clean.parquet"
REPORT_PATH = DATA_DIR / "preprocess_report.json"

TEXT_COLUMNS = ["customer_name", "region", "city", "category", "product", "payment_type", "status"]
CATEGORICAL_COLUMNS = ["region", "city", "category", "product", "payment_type", "status"]
REQUIRED_COLUMNS = ["customer_name", "city", "payment_type", "order_date", "region", "category"]
MONEY_COLUMNS = ["unit_price", "discount", "total_amount"]

MONTH_NAMES_RU = {
    1: "Январь", 2: "Февраль", 3: "Март", 4: "Апрель", 5: "Май", 6: "Июнь",
    7: "Июль", 8: "Август", 9: "Сентябрь", 10: "Октябрь", 11: "Ноябрь", 12: "Декабрь",
}


def normalize_text(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Убирает лишние пробелы и приводит варианты написания категорий к одному виду."""
    df = df.copy()
    changed = 0
    for column in TEXT_COLUMNS:
        if column not in df.columns:
            continue
        original = df[column].astype("string")
        cleaned = original.str.strip().str.replace(r"\s+", " ", regex=True)
        changed += int((cleaned != original).sum())
        df[column] = cleaned

    for column in CATEGORICAL_COLUMNS:
        if column not in df.columns:
            continue
        series = df[column]
        keys = series.str.lower()
        # Для каждого написания выбираем самый частый вариант: "москва" -> "Москва".
        canonical = series.groupby(keys, dropna=True).agg(lambda s: s.value_counts().index[0])
        df[column] = keys.map(canonical)
    return df, changed


def handle_missing(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Удаляет строки без обязательных для анализа полей."""
    before = len(df)
    df = df.dropna(subset=[c for c in REQUIRED_COLUMNS if c in df.columns]).copy()
    return df, before - len(df)


def drop_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Удаляет дубликаты по бизнес-полям (order_id — технический ключ)."""
    subset = [c for c in df.columns if c != "order_id"]
    before = len(df)
    df = df.drop_duplicates(subset=subset, keep="first").copy()
    return df, before - len(df)


def fix_types(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Приводит типы: дата, числа, категории."""
    df = df.copy()
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    for column in MONEY_COLUMNS:
        # numeric(x, y) из PostgreSQL приходит как Decimal -> float
        df[column] = pd.to_numeric(df[column], errors="coerce").astype(float)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").astype("int64")

    for column in CATEGORICAL_COLUMNS:
        df[column] = df[column].astype("category")

    dtypes = {c: str(df[c].dtype) for c in ["order_date", "quantity", *MONEY_COLUMNS]}
    return df, dtypes


def remove_anomalies(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Убирает некорректные значения и статистические выбросы."""
    df = df.copy()
    stats: dict[str, int] = {}

    mask_negative = (df["quantity"] <= 0) | (df["unit_price"] <= 0) | (df["total_amount"] <= 0)
    stats["некорректные значения (<= 0)"] = int(mask_negative.sum())
    df = df[~mask_negative]

    # Выбросы по количеству товара в заказе: правило Тьюки с коэффициентом 3.
    q1, q3 = df["quantity"].quantile([0.25, 0.75])
    iqr = q3 - q1
    upper = q3 + 3 * iqr
    mask_outliers = df["quantity"] > upper
    stats[f"выбросы quantity > {upper:.0f} (IQR x3)"] = int(mask_outliers.sum())
    df = df[~mask_outliers]

    return df.copy(), stats


def add_features(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Добавляет производные признаки для анализа."""
    df = df.copy()
    df["revenue"] = (df["quantity"] * df["unit_price"] * (1 - df["discount"])).round(2)
    mismatch = int((df["revenue"] - df["total_amount"]).abs().gt(1).sum())

    df["year"] = df["order_date"].dt.year
    df["quarter"] = df["order_date"].dt.quarter
    df["month"] = df["order_date"].dt.month
    df["month_name"] = df["month"].map(MONTH_NAMES_RU)
    df["year_month"] = df["order_date"].dt.strftime("%Y-%m")
    df["weekday"] = df["order_date"].dt.weekday
    df["weekday_name"] = df["weekday"].map(dict(enumerate(WEEKDAY_ORDER)))
    df["weekday_name"] = pd.Categorical(df["weekday_name"], categories=WEEKDAY_ORDER, ordered=True)
    df["is_weekend"] = df["weekday"] >= 5
    df["has_discount"] = df["discount"] > 0
    df["discount_pct"] = (df["discount"] * 100).round(1)
    df["price_segment"] = pd.cut(
        df["unit_price"],
        bins=[0, 5_000, 25_000, np.inf],
        labels=["Бюджетный", "Средний", "Премиум"],
    )
    df["month_name"] = pd.Categorical(df["month_name"], categories=list(MONTH_NAMES_RU.values()), ordered=True)

    extra = {"Расхождения total_amount и расчётной выручки (>1 ₽)": mismatch}
    return df, extra


def preprocess(df_raw: pd.DataFrame, save: bool = True) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Полный пайплайн предобработки. Возвращает (DataFrame, отчёт)."""
    report: dict[str, Any] = {"Загружено из PostgreSQL": len(df_raw)}
    df = df_raw.copy()

    df, fixed_text = normalize_text(df)
    report["Исправлено текстовых значений (пробелы/регистр)"] = fixed_text

    df, dropped_missing = handle_missing(df)
    report["Удалено строк с пропусками"] = dropped_missing

    df, dropped_dupes = drop_duplicates(df)
    report["Удалено дубликатов"] = dropped_dupes

    df, dtypes = fix_types(df)
    report["Типы после приведения"] = ", ".join(f"{k}: {v}" for k, v in dtypes.items())

    df, anomaly_stats = remove_anomalies(df)
    report.update({f"Удалено: {k}": v for k, v in anomaly_stats.items()})

    df, extra = add_features(df)
    report.update(extra)

    df = df.sort_values(["order_date", "order_id"]).reset_index(drop=True)
    report["Итоговый размер"] = len(df)
    report["Колонок после обработки"] = df.shape[1]

    if save:
        ensure_dirs()
        df.to_parquet(CLEAN_PATH, index=False)
        REPORT_PATH.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
        )

    return df, report


def load_report() -> dict[str, Any]:
    if REPORT_PATH.exists():
        return json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    return {}


def load_or_build(refresh: bool = False) -> pd.DataFrame:
    """Читает очищенный DataFrame из parquet-кэша, при необходимости пересобирает из БД."""
    if CLEAN_PATH.exists() and not refresh:
        return pd.read_parquet(CLEAN_PATH)

    from src.load_data import load_sales

    clean, _ = preprocess(load_sales())
    return clean


def main() -> None:
    from src.load_data import load_sales

    raw = load_sales()
    clean, report = preprocess(raw)

    print("\n=== Отчёт предобработки ===")
    for key, value in report.items():
        print(f"{key}: {value}")
    print(f"\nОчищенный DataFrame: {clean.shape[0]} строк x {clean.shape[1]} колонок")
    print(f"Сохранено: {CLEAN_PATH}")
    print(f"Отчёт: {REPORT_PATH}")
    print("\nЧисловые признаки:")
    print(clean[["quantity", "unit_price", "discount", "total_amount", "revenue"]].describe().to_string())


if __name__ == "__main__":
    main()
