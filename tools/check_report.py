"""Проверка собранного отчёта: структура, подписи и оценка объёма в страницах."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from docx import Document  # noqa: E402
from docx.shared import Emu  # noqa: E402

PATH = ROOT / "Отчет_анализ_продаж_интернет_магазина.docx"
document = Document(PATH)

chars = 0
code_lines = 0
figures: list[tuple[str, float]] = []
tables: list[str] = []

for paragraph in document.paragraphs:
    style = paragraph.style.name
    text = paragraph.text.strip()
    if style == "CodeBlock":
        code_lines += 1
    else:
        chars += len(paragraph.text)
    if style == "FigureCaption":
        figures.append((text, 0.0))
    if style == "TableCaption" and text:
        tables.append(text)

image_heights = [shape.height for shape in document.inline_shapes]

print("=== ЗАГОЛОВКИ ===")
for paragraph in document.paragraphs:
    if paragraph.style.name in {"Heading 1", "Heading 2"}:
        prefix = "" if paragraph.style.name == "Heading 1" else "    "
        print(f"{prefix}{paragraph.text}")

print("\n=== ПОДПИСИ ТАБЛИЦ, РИСУНКОВ И ЛИСТИНГОВ ===")
for text in tables:
    print(f"  {text}")
print(f"  (всего подписей: {len(tables)})")

print("\n=== ПОДПИСИ РИСУНКОВ ===")
for index, (text, _) in enumerate(figures, start=1):
    print(f"  {index:3d}. {text}")

print("\n=== ОБЪЁМ ===")
text_pages = chars / 2000
code_pages = code_lines / 55
figure_cm = sum(height / 360000 for height in image_heights) + len(image_heights) * 1.1
figure_pages = figure_cm / 25.7
table_rows = sum(len(table.rows) for table in document.tables)
table_pages = table_rows / 30
service = 3

print(f"символов текста: {chars} -> {text_pages:.1f} стр.")
print(f"строк кода: {code_lines} -> {code_pages:.1f} стр.")
print(f"изображений: {len(image_heights)} (суммарно {figure_cm:.0f} см) -> {figure_pages:.1f} стр.")
print(f"таблиц: {len(document.tables)}, строк {table_rows} -> {table_pages:.1f} стр.")
print(f"служебные страницы (титул, содержание, разрывы): {service}")
print(f"ИТОГО оценка: {text_pages + code_pages + figure_pages + table_pages + service:.0f} страниц")
print(f"\nТаблиц в документе: {len(document.tables)}, изображений: {len(image_heights)}")
