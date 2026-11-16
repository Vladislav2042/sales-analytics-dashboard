"""Пункт 1 ТЗ (часть B): загрузка таблицы sales из PostgreSQL в pandas DataFrame."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):  # запуск напрямую: python src/load_data.py
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from sqlalchemy import text

from src.config import get_engine, get_settings

SELECT_ALL_SQL = "SELECT * FROM sales ORDER BY order_date, order_id"


def load_sales() -> pd.DataFrame:
    """Читает таблицу sales целиком и возвращает DataFrame."""
    settings = get_settings()
    engine = get_engine()

    with engine.connect() as conn:
        df = pd.read_sql(text(SELECT_ALL_SQL), conn)

    if df.empty:
        raise RuntimeError(
            "Таблица sales пуста. Сначала выполните: .venv\\Scripts\\python.exe db\\02_seed.py"
        )

    if len(df) <= 1000:
        print(f"[load] ВНИМАНИЕ: по ТЗ требуется > 1000 записей, сейчас {len(df)}")

    print(
        f"[load] PostgreSQL {settings.host}:{settings.port}/{settings.dbname} -> DataFrame: "
        f"{len(df)} строк, {df.shape[1]} колонок"
    )
    return df


def describe_frame(df: pd.DataFrame) -> str:
    """Краткое текстовое описание DataFrame (типы + пропуски) для отчёта."""
    lines = []
    for column in df.columns:
        lines.append(
            f"{column:<15} {str(df[column].dtype):<12} пропусков: {int(df[column].isna().sum())}"
        )
    return "\n".join(lines)


def main() -> None:
    df = load_sales()
    print(describe_frame(df))
    print("\nПервые 5 строк:")
    print(df.head().to_string())


if __name__ == "__main__":
    main()
