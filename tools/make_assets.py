"""Готовит изображения для отчёта.

1. Результаты реальных SQL-запросов к базе shop_analytics (рендер консольного вывода).
2. Схемы: архитектура решения, структура веб-интерфейса.
3. Диаграмма эффекта предобработки.
4. Статические изображения графиков Plotly Express (нужен браузерный движок kaleido).

Запуск:
    .venv\\Scripts\\python.exe tools\\make_assets.py            # всё, кроме Plotly
    .venv\\Scripts\\python.exe tools\\make_assets.py --plotly   # + графики Plotly в PNG
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import psycopg  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from src.config import get_settings  # noqa: E402

SHOTS = ROOT / "reports" / "shots"
PLOTLY_PNG = ROOT / "reports" / "plotly_png"
FONT_REGULAR = r"C:\Windows\Fonts\consola.ttf"
FONT_BOLD = r"C:\Windows\Fonts\consolab.ttf"

QUERIES: list[tuple[str, str, str]] = [
    (
        "db_01_tables",
        "Список таблиц базы данных",
        "SELECT table_schema, table_name, table_type FROM information_schema.tables "
        "WHERE table_schema = 'public' ORDER BY table_name",
    ),
    (
        "db_02_count",
        "Размер таблицы sales и период данных",
        "SELECT COUNT(*) AS records, MIN(order_date) AS first_day, MAX(order_date) AS last_day "
        "FROM sales",
    ),
    (
        "db_03_structure",
        "Структура таблицы sales",
        "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
        "WHERE table_name = 'sales' ORDER BY ordinal_position",
    ),
    (
        "db_04_sample",
        "Первые 10 записей таблицы sales",
        "SELECT order_id, order_date, region, category, product, quantity, total_amount "
        "FROM sales ORDER BY order_id LIMIT 10",
    ),
    (
        "db_05_group",
        "Выручка и число заказов по категориям (до предобработки)",
        "SELECT category, COUNT(*) AS orders, ROUND(SUM(total_amount)) AS revenue "
        "FROM sales GROUP BY category ORDER BY revenue DESC",
    ),
    (
        "db_06_dirty",
        "Подсчёт записей с некорректными значениями",
        "SELECT COUNT(*) AS negative_rows FROM sales "
        "WHERE quantity <= 0 OR unit_price <= 0 OR total_amount <= 0",
    ),
    (
        "db_07_month",
        "Выручка по месяцам",
        "SELECT to_char(date_trunc('month', order_date), 'YYYY-MM') AS month, "
        "COUNT(*) AS orders, ROUND(SUM(total_amount)) AS revenue FROM sales GROUP BY 1 ORDER BY 1",
    ),
]


def fetch(sql: str) -> tuple[list[str], list[list[str]]]:
    """Выполняет запрос и возвращает заголовки и строки в виде текста."""
    with psycopg.connect(**get_settings().connect_kwargs()) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            headers = [description[0] for description in cur.description]
            rows = cur.fetchall()
    return headers, [["" if value is None else str(value) for value in row] for row in rows]


def render_console(path: Path, sql: str, headers: list[str], rows: list[list[str]],
                   scale: int = 3) -> None:
    """Рисует консольный вывод запроса (реальные данные) как изображение.

    scale — запас по разрешению: в отчёте изображение масштабируется до ширины
    страницы, поэтому рисуем с трёхкратным увеличением точек.
    """
    font = ImageFont.truetype(FONT_REGULAR, 17 * scale)
    bold = ImageFont.truetype(FONT_BOLD, 17 * scale)
    char_width = font.getlength("M")

    widths = []
    for index, header in enumerate(headers):
        column = [header] + [row[index] for row in rows]
        widths.append(max(len(value) for value in column))

    def line(values: list[str], aligns: list[str] | None = None) -> str:
        parts = []
        for index, value in enumerate(values):
            aligns = aligns or ["<"] * len(values)
            parts.append(f"{value:{aligns[index]}{widths[index]}}")
        return " | ".join(parts)

    separator = "-+-".join("-" * width for width in widths)
    body = [line(headers), separator] + [line(row) for row in rows]
    tail = f"({len(rows)} строк)"

    sql_text = f"shop_analytics=# {sql};"
    sql_lines = [sql_text[i : i + 150] for i in range(0, len(sql_text), 150)]

    padding = 18 * scale
    line_height = 25 * scale
    width = int(padding * 2 + char_width * (len(separator) + 2))
    height = int(padding * 2 + line_height * (len(sql_lines) + len(body) + 3))

    image = Image.new("RGB", (width, height), "#10141a")
    draw = ImageDraw.Draw(image)

    y = padding
    for sql_line in sql_lines:
        draw.text((padding, y), sql_line, font=font, fill="#8fbcbb")
        y += line_height
    y += line_height // 2
    for index, text_line in enumerate(body):
        draw.text((padding, y), text_line, font=bold if index == 0 else font,
                  fill="#eceff4" if index == 0 else "#d8dee9")
        y += line_height
    draw.text((padding, y + line_height // 2), tail, font=font, fill="#7f8c9b")

    image.save(path)
    print(f"[ok] {path.name}: {len(rows)} строк")


def box(ax, x, y, w, h, text, color="#dbeafe", edge="#1e40af", size=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                                linewidth=1.2, edgecolor=edge, facecolor=color))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, wrap=True)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14,
                                 linewidth=1.2, color="#334155"))


def scheme_architecture() -> None:
    fig, ax = plt.subplots(figsize=(10, 6.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    box(ax, 3.0, 6.3, 4.0, 0.7, "Пользователь (браузер)\nhttp://127.0.0.1:8050", "#fde68a", "#b45309", 9)
    box(ax, 3.0, 5.2, 4.0, 0.85, "Веб-интерфейс Dash (app.py)\nвкладки, фильтры, KPI, колбэки", "#c7d2fe", "#3730a3")
    box(ax, 0.4, 3.9, 4.4, 0.85, "Графики Seaborn (14)\nрендер в PNG", "#bbf7d0", "#15803d")
    box(ax, 5.2, 3.9, 4.4, 0.85, "Графики Plotly Express (14)\nинтерактивные фигуры", "#bbf7d0", "#15803d")
    box(ax, 3.0, 2.9, 4.0, 0.75, "Очищенный DataFrame\n2416 строк × 25 признаков", "#fecdd3", "#9f1239")
    box(ax, 3.0, 2.0, 4.0, 0.72, "parquet-кэш data/clean.parquet", "#e2e8f0", "#475569", 8)
    box(ax, 3.0, 1.05, 4.0, 0.75, "Модуль предобработки\nsrc/preprocess.py", "#fecdd3", "#9f1239")
    box(ax, 3.0, 0.12, 4.0, 0.75, "Загрузка данных\nsrc/load_data.py (SQLAlchemy + psycopg)", "#fecdd3", "#9f1239")
    box(ax, 0.4, 0.12, 2.2, 0.75, "PostgreSQL 16\nБД shop_analytics\nтаблица sales (2515 строк)", "#bae6fd", "#0369a1", 8)

    arrow(ax, 5.0, 6.3, 5.0, 6.05)
    arrow(ax, 5.0, 5.2, 5.0, 4.75)
    arrow(ax, 3.5, 4.75, 2.6, 4.75)
    arrow(ax, 2.6, 3.9, 3.4, 3.65)
    arrow(ax, 6.4, 3.9, 6.4, 3.65)
    arrow(ax, 5.0, 2.9, 5.0, 2.72)
    arrow(ax, 5.0, 2.0, 5.0, 1.8)
    arrow(ax, 5.0, 1.05, 5.0, 0.87)
    arrow(ax, 3.0, 0.5, 2.6, 0.5)

    ax.set_title("Архитектура решения и поток данных", fontsize=12)
    fig.tight_layout()
    fig.savefig(SHOTS / "scheme_architecture.png", dpi=160, facecolor="white")
    plt.close(fig)
    print("[ok] scheme_architecture.png")


def scheme_dash_layout() -> None:
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.4)
    ax.axis("off")

    box(ax, 0.3, 5.5, 9.4, 0.7, "Заголовок: «Анализ продаж интернет-магазина» + источник данных (PostgreSQL, 2416 записей)",
        "#e2e8f0", "#475569", 9)
    box(ax, 0.3, 4.5, 9.4, 0.85, "Панель фильтров: период (DatePickerRange) | категории | регионы | способ оплаты | «Сбросить фильтры»",
        "#fef3c7", "#b45309", 9)
    labels = ["Выручка", "Средний чек", "Клиентов", "Топ-категория", "Топ-регион", "Средняя скидка"]
    for index, label in enumerate(labels):
        box(ax, 0.3 + index * 1.58, 3.5, 1.45, 0.75, label, "#dcfce7", "#15803d", 8)
    tabs = ["Обзор", "Plotly Express (14)", "Seaborn (14)", "Данные"]
    for index, label in enumerate(tabs):
        box(ax, 0.3 + index * 2.38, 2.75, 2.25, 0.6, label, "#c7d2fe", "#3730a3", 9)
    box(ax, 0.3, 0.3, 9.4, 2.25,
        "Область содержимого вкладки:\n\n"
        "• карточка графика = заголовок + график + текстовый вывод по данным\n"
        "• Plotly Express — интерактивные графики dcc.Graph\n"
        "• Seaborn — изображения PNG, кэшируются по набору фильтров\n"
        "• «Данные» — таблица с сортировкой, поиском и экспортом в CSV, отчёт предобработки",
        "#f1f5f9", "#94a3b8", 9)

    ax.set_title("Структура веб-интерфейса Dash", fontsize=12)
    fig.tight_layout()
    fig.savefig(SHOTS / "scheme_dash.png", dpi=160, facecolor="white")
    plt.close(fig)
    print("[ok] scheme_dash.png")


def fig_preprocess_steps() -> None:
    report = json.loads((ROOT / "data" / "preprocess_report.json").read_text(encoding="utf-8"))
    steps = [
        ("Загружено из PostgreSQL", report.get("Загружено из PostgreSQL", 0),
         report.get("Удалено строк с пропусками", 0)),
        ("Удаление дубликатов", report.get("Загружено из PostgreSQL", 0),
         report.get("Удалено дубликатов", 0)),
    ]
    removed = [
        ("Строки с пропусками", report.get("Удалено строк с пропусками", 0)),
        ("Дубликаты", report.get("Удалено дубликатов", 0)),
        ("Некорректные значения (<= 0)", report.get("Удалено: некорректные значения (<= 0)", 0)),
        ("Выбросы по количеству (IQR ×3)", report.get("Удалено: выбросы quantity > 9 (IQR x3)", 0)),
    ]
    removed = [(name, value) for name, value in removed]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    names = [name for name, _ in removed]
    values = [value for _, value in removed]
    ax1.barh(names, values, color="#ef4444")
    for index, value in enumerate(values):
        ax1.text(value + 0.7, index, str(value), va="center", fontsize=9)
    ax1.set_xlabel("Удалено строк")
    ax1.set_title("Эффект шагов очистки данных")
    ax1.invert_yaxis()
    ax1.set_xlim(0, max(values) * 1.25)
    ax1.grid(axis="x", alpha=0.3)

    total = report.get("Итоговый размер", 0)
    loaded = report.get("Загружено из PostgreSQL", 0)
    ax2.bar(["Загружено из БД"], [loaded], color="#60a5fa")
    ax2.bar(["После предобработки"], [total], color="#22c55e")
    ax2.text(0, loaded + 30, str(loaded), ha="center", fontsize=10)
    ax2.text(1, total + 30, str(total), ha="center", fontsize=10)
    ax2.set_ylabel("Строк в таблице")
    ax2.set_title("Размер данных до и после обработки")
    ax2.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    fig.savefig(SHOTS / "fig_preprocess_steps.png", dpi=160, facecolor="white")
    plt.close(fig)
    print("[ok] fig_preprocess_steps.png")


def export_plotly() -> None:
    """Статические PNG графиков Plotly Express (требуется браузерный движок)."""
    PLOTLY_PNG.mkdir(parents=True, exist_ok=True)
    from src.analysis_plotly import PLOTLY_PLOTS
    from src.preprocess import load_or_build

    df = load_or_build()
    for spec in PLOTLY_PLOTS:
        figure = spec.builder(df)
        figure.write_image(PLOTLY_PNG / f"{spec.key}.png", width=1100, height=620, scale=1.6)
        print(f"[ok] plotly_png/{spec.key}.png")


def main() -> int:
    parser = argparse.ArgumentParser(description="Изображения для отчёта")
    parser.add_argument("--plotly", action="store_true", help="экспортировать графики Plotly в PNG")
    args = parser.parse_args()

    SHOTS.mkdir(parents=True, exist_ok=True)

    for key, _title, sql in QUERIES:
        headers, rows = fetch(sql)
        render_console(SHOTS / f"{key}.png", sql, headers, rows)

    scheme_architecture()
    scheme_dash_layout()
    fig_preprocess_steps()

    if args.plotly:
        export_plotly()

    print(f"\nИзображения: {SHOTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
