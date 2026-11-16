"""Создание БД shop_analytics и наполнение таблицы sales (> 1000 записей).

Запуск:  .venv\\Scripts\\python.exe db\\02_seed.py

Скрипт идемпотентен: таблица пересоздаётся по схеме db/01_schema.sql и
заполняется заново 2500 сгенерированными записями (seed фиксирован).

Часть записей намеренно «грязная» (пропуски, дубликаты, отрицательные
количества, выбросы, лишние пробелы и регистр в тексте) — чтобы пункт 2 ТЗ
(предобработка средствами pandas) был содержательным.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np
import psycopg
from faker import Faker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import Settings, get_settings  # noqa: E402

SCHEMA_FILE = Path(__file__).with_name("01_schema.sql")
N_ROWS = 2500
SEED = 42
START_DATE = np.datetime64("2024-01-01")
N_DAYS = 546  # 2024-01-01 .. 2025-06-30

REGION_CITIES: dict[str, list[str]] = {
    "Москва": ["Москва", "Химки", "Подольск"],
    "Санкт-Петербург": ["Санкт-Петербург", "Пушкин", "Колпино"],
    "Новосибирск": ["Новосибирск", "Бердск"],
    "Екатеринбург": ["Екатеринбург", "Верхняя Пышма"],
    "Казань": ["Казань", "Зеленодольск"],
    "Краснодар": ["Краснодар", "Сочи", "Анапа"],
    "Нижний Новгород": ["Нижний Новгород", "Дзержинск"],
    "Владивосток": ["Владивосток", "Артём"],
}
REGION_WEIGHTS = [0.28, 0.16, 0.11, 0.11, 0.09, 0.11, 0.08, 0.06]

CATEGORY_PRODUCTS: dict[str, list[str]] = {
    "Электроника": ["Смартфон", "Ноутбук", "Наушники", "Планшет", "Монитор"],
    "Бытовая техника": ["Пылесос", "Кофемашина", "Микроволновка", "Холодильник", "Стиральная машина"],
    "Одежда": ["Куртка", "Кроссовки", "Джинсы", "Футболка", "Свитер"],
    "Книги": ["Роман", "Учебник", "Комикс", "Справочник", "Аудиокнига"],
    "Косметика": ["Крем для лица", "Шампунь", "Парфюм", "Тушь", "Помада"],
    "Спорт": ["Велосипед", "Гантели", "Коврик для йоги", "Термокружка", "Рюкзак"],
}
CATEGORY_WEIGHTS = [0.30, 0.20, 0.18, 0.09, 0.13, 0.10]
CATEGORY_PRICE: dict[str, tuple[int, int]] = {
    "Электроника": (3_500, 95_000),
    "Бытовая техника": (2_500, 72_000),
    "Одежда": (900, 16_000),
    "Книги": (280, 2_400),
    "Косметика": (250, 6_500),
    "Спорт": (500, 42_000),
}

PAYMENT_TYPES = ["Карта", "СБП", "Онлайн-кошелёк", "Наличные", "Рассрочка"]
PAYMENT_WEIGHTS = [0.42, 0.22, 0.16, 0.12, 0.08]
STATUSES = ["Доставлен", "В пути", "Обрабатывается", "Отменён", "Возврат"]
STATUS_WEIGHTS = [0.62, 0.14, 0.11, 0.08, 0.05]

COLUMNS = (
    "order_id", "order_date", "customer_name", "region", "city", "category", "product",
    "quantity", "unit_price", "discount", "total_amount", "payment_type", "status",
)
INSERT_SQL = f"INSERT INTO sales ({', '.join(COLUMNS)}) VALUES ({', '.join(['%s'] * len(COLUMNS))})"


def build_rows(rng: np.random.Generator, fake: Faker) -> list[dict[str, Any]]:
    """Генерирует «чистые» записи о продажах."""
    # Сезонность: ноябрь-декабрь — пик продаж, январь-февраль — спад.
    days = np.arange(N_DAYS)
    months = ((START_DATE + days.astype("timedelta64[D]")).astype("datetime64[M]").astype(int) % 12) + 1
    day_weights = np.where(np.isin(months, [11, 12]), 2.2, np.where(np.isin(months, [1, 2]), 0.7, 1.0))
    day_weights = day_weights / day_weights.sum()
    chosen_days = rng.choice(days, size=N_ROWS, p=day_weights)
    order_dates = (START_DATE + chosen_days.astype("timedelta64[D]")).astype(object)

    regions = list(REGION_CITIES)
    categories = list(CATEGORY_PRODUCTS)

    rows: list[dict[str, Any]] = []
    for i in range(N_ROWS):
        region = str(rng.choice(regions, p=REGION_WEIGHTS))
        category = str(rng.choice(categories, p=CATEGORY_WEIGHTS))
        low, high = CATEGORY_PRICE[category]
        unit_price = float(np.round(rng.uniform(low, high), 2))
        quantity = int(rng.choice([1, 2, 3, 4, 5, 6], p=[0.38, 0.26, 0.16, 0.10, 0.06, 0.04]))
        discount = 0.0 if rng.random() < 0.45 else float(rng.choice([0.05, 0.10, 0.15, 0.20, 0.25, 0.30]))
        rows.append(
            {
                "order_id": i + 1,
                "order_date": order_dates[i],
                "customer_name": fake.name(),
                "region": region,
                "city": str(rng.choice(REGION_CITIES[region])),
                "category": category,
                "product": str(rng.choice(CATEGORY_PRODUCTS[category])),
                "quantity": quantity,
                "unit_price": unit_price,
                "discount": discount,
                "total_amount": float(np.round(quantity * unit_price * (1 - discount), 2)),
                "payment_type": str(rng.choice(PAYMENT_TYPES, p=PAYMENT_WEIGHTS)),
                "status": str(rng.choice(STATUSES, p=STATUS_WEIGHTS)),
            }
        )
    return rows


def make_dirty(rows: list[dict[str, Any]], rng: np.random.Generator) -> dict[str, int]:
    """Портит часть записей, имитируя реальные проблемы с качеством данных."""
    n = len(rows)
    stats: dict[str, int] = {}

    picks = rng.choice(n, size=30, replace=False)
    for idx in picks:
        rows[int(idx)]["customer_name"] = None
    stats["пропуски customer_name"] = len(picks)

    picks = rng.choice(n, size=20, replace=False)
    for idx in picks:
        rows[int(idx)]["payment_type"] = None
    stats["пропуски payment_type"] = len(picks)

    picks = rng.choice(n, size=15, replace=False)
    for idx in picks:
        rows[int(idx)]["city"] = None
    stats["пропуски city"] = len(picks)

    picks = rng.choice(n, size=12, replace=False)
    for idx in picks:
        row = rows[int(idx)]
        row["quantity"] = -int(row["quantity"])
        row["total_amount"] = -float(row["total_amount"])
    stats["отрицательные quantity/total"] = len(picks)

    picks = rng.choice(n, size=8, replace=False)
    for idx in picks:
        row = rows[int(idx)]
        row["quantity"] = int(rng.integers(200, 900))
        row["total_amount"] = float(
            np.round(row["quantity"] * row["unit_price"] * (1 - row["discount"]), 2)
        )
    stats["выбросы quantity"] = len(picks)

    picks = rng.choice(n, size=25, replace=False)
    for idx in picks:
        row = rows[int(idx)]
        row["region"] = f"  {row['region'].lower()} "
        row["category"] = f" {row['category'].upper()}  "
    stats["грязный текст (регистр/пробелы)"] = len(picks)

    # Дубликаты: те же бизнес-данные, но новый order_id (PK остаётся уникальным).
    next_id = max(int(r["order_id"]) for r in rows) + 1
    picks = rng.choice(n, size=15, replace=False)
    for idx in picks:
        clone = dict(rows[int(idx)])
        clone["order_id"] = next_id
        next_id += 1
        rows.append(clone)
    stats["дубликаты бизнес-записей"] = len(picks)

    return stats


def ensure_database(settings: Settings) -> None:
    """Создаёт базу данных, если её ещё нет (подключение к служебной БД postgres)."""
    kwargs = settings.connect_kwargs()
    dbname = kwargs.pop("dbname")
    with psycopg.connect(dbname="postgres", autocommit=True, **kwargs) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
            if cur.fetchone():
                print(f"[db] база '{dbname}' уже существует")
                return
            cur.execute(f'CREATE DATABASE "{dbname}"')
            print(f"[db] база '{dbname}' создана")


def main() -> None:
    settings = get_settings()
    ensure_database(settings)

    rng = np.random.default_rng(SEED)
    fake = Faker("ru_RU")
    Faker.seed(SEED)

    rows = build_rows(rng, fake)
    dirty_stats = make_dirty(rows, rng)

    values = [tuple(row[col] for col in COLUMNS) for row in rows]

    with psycopg.connect(**settings.connect_kwargs()) as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_FILE.read_text(encoding="utf-8"))
            cur.execute("TRUNCATE TABLE sales")
            cur.executemany(INSERT_SQL, values)
        conn.commit()

        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM sales")
            total = cur.fetchone()[0]
            cur.execute(
                "SELECT COUNT(*), MIN(order_date), MAX(order_date), "
                "ROUND(SUM(total_amount)::numeric, 2) FROM sales"
            )
            cnt, dmin, dmax, total_sum = cur.fetchone()

    print(f"[db] {settings.dbname}.sales: {total} записей (нужно > 1000)")
    print(f"[db] период: {dmin} .. {dmax}, суммарная выручка: {total_sum}")
    print("[db] намеренно испорченные записи:")
    for name, count in dirty_stats.items():
        print(f"      - {name}: {count}")
    print("[db] готово")


if __name__ == "__main__":
    main()
