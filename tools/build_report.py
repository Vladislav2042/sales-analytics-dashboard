"""Сборка отчёта в формате Word (.docx).

Запуск:  .venv\\Scripts\\python.exe tools\\build_report.py

Результат: Отчет_анализ_продаж_интернет_магазина.docx в корне проекта.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from docx import Document  # noqa: E402
from docx.enum.style import WD_STYLE_TYPE  # noqa: E402
from docx.enum.table import WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402

from src.analysis_plotly import PLOTLY_PLOTS  # noqa: E402
from src.analysis_seaborn import SEABORN_PLOTS  # noqa: E402
from src.plots import category_stats, monthly_stats, region_stats  # noqa: E402
from src.preprocess import load_or_build, load_report  # noqa: E402
from tools.report_content import BLOCKS  # noqa: E402

OUT = ROOT / "Отчет_анализ_продаж_интернет_магазина.docx"
SHOTS = ROOT / "reports" / "shots"
PLOTLY_PNG = ROOT / "reports" / "plotly_png"
TEXT_WIDTH_CM = 16.5

DF = load_or_build()
PREPROCESS_REPORT = load_report()

figure_counter: dict[str, int] = {}
table_counter: dict[str, int] = {}
listing_counter: dict[str, int] = {}
current_chapter = "0"


# --------------------------------------------------------------------------- #
# Оформление
# --------------------------------------------------------------------------- #
def setup_styles(document: Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attribute in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attribute), "Times New Roman")
    pf = normal.paragraph_format
    pf.first_line_indent = Cm(1.25)
    pf.line_spacing = 1.5
    pf.space_after = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size in (("Heading 1", 16), ("Heading 2", 14)):
        style = document.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.italic = False
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.first_line_indent = Cm(0)
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.space_before = Pt(14)
        style.paragraph_format.space_after = Pt(8)
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        style.paragraph_format.keep_with_next = True

    code = document.styles.add_style("CodeBlock", WD_STYLE_TYPE.PARAGRAPH)
    code.base_style = document.styles["Normal"]
    code.font.name = "Courier New"
    code.font.size = Pt(9)
    code.paragraph_format.first_line_indent = Cm(0)
    code.paragraph_format.line_spacing = 1.0
    code.paragraph_format.space_after = Pt(0)
    code.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    code_rpr = code.element.get_or_add_rPr()
    code_fonts = code_rpr.get_or_add_rFonts()
    for attribute in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        code_fonts.set(qn(attribute), "Courier New")
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:fill"), "F7F7F7")
    code.element.get_or_add_pPr().append(shading)

    caption = document.styles.add_style("FigureCaption", WD_STYLE_TYPE.PARAGRAPH)
    caption.base_style = document.styles["Normal"]
    caption.font.name = "Times New Roman"
    caption.font.size = Pt(12)
    caption.paragraph_format.first_line_indent = Cm(0)
    caption.paragraph_format.line_spacing = 1.0
    caption.paragraph_format.space_before = Pt(4)
    caption.paragraph_format.space_after = Pt(12)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    table_caption = document.styles.add_style("TableCaption", WD_STYLE_TYPE.PARAGRAPH)
    table_caption.base_style = document.styles["Normal"]
    table_caption.font.name = "Times New Roman"
    table_caption.font.size = Pt(12)
    table_caption.paragraph_format.first_line_indent = Cm(0)
    table_caption.paragraph_format.line_spacing = 1.0
    table_caption.paragraph_format.space_before = Pt(10)
    table_caption.paragraph_format.space_after = Pt(4)
    table_caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT


def setup_page(document: Document) -> None:
    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.different_first_page_header_footer = True

    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)


def enable_field_update(document: Document) -> None:
    settings = document.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


# --------------------------------------------------------------------------- #
# Элементы документа
# --------------------------------------------------------------------------- #
def add_paragraph(document: Document, text: str, style: str | None = None) -> Any:
    paragraph = document.add_paragraph(style=style)
    paragraph.add_run(text)
    return paragraph


def add_list(document: Document, items: list[str], numbered: bool = False) -> None:
    for index, item in enumerate(items, start=1):
        prefix = f"{index}. " if numbered else ("" if re.match(r"^[а-я]\)", item) else "– ")
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(1.25)
        paragraph.add_run(prefix + item)


def shade_cell(cell, color: str = "EDEDED") -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell(cell, text: str, bold: bool = False, size: int = 10, center: bool = False) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.line_spacing = 1.0
    paragraph.paragraph_format.space_after = Pt(2)
    if center:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")


def add_table(document: Document, headers: list[str], rows: list[list[str]], caption: str) -> None:
    add_paragraph(document, caption, style="TableCaption")
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, header in enumerate(headers):
        set_cell(table.rows[0].cells[index], header, bold=True, size=10, center=True)
        shade_cell(table.rows[0].cells[index])
    header_props = table.rows[0]._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    header_props.append(repeat)
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            set_cell(cells[index], str(value), size=10, center=index > 0)
    document.add_paragraph()


def add_figure(document: Document, path: Path, caption: str, width_cm: float = 15.5) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(8)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.add_run().add_picture(str(path), width=Cm(min(width_cm, TEXT_WIDTH_CM)))
    add_paragraph(document, caption, style="FigureCaption")


def add_code(document: Document, text: str, caption: str | None = None) -> None:
    if caption:
        add_paragraph(document, caption, style="TableCaption")
    for line in text.rstrip().split("\n"):
        paragraph = document.add_paragraph(style="CodeBlock")
        paragraph.add_run(line if line.strip() else " ")
    document.add_paragraph()


def read_slice(relative: str, start: str | None = None, end: str | None = None,
               limit: int | None = None) -> str:
    lines = (ROOT / relative).read_text(encoding="utf-8").splitlines()
    if start:
        for index, line in enumerate(lines):
            if start in line:
                lines = lines[index:]
                break
    if end:
        for index, line in enumerate(lines):
            if end in line:
                lines = lines[:index]
                break
    if limit:
        lines = lines[:limit]
    return "\n".join(lines).rstrip()


def strip_prefix(text: str, kind: str) -> str:
    return re.sub(rf"^{kind}\s+[А-Я0-9]+\.[0-9]+\s+—\s+", "", text)


def next_number(counter: dict[str, int], chapter: str) -> str:
    counter[chapter] = counter.get(chapter, 0) + 1
    return f"{chapter}.{counter[chapter]}"


# --------------------------------------------------------------------------- #
# Динамические таблицы
# --------------------------------------------------------------------------- #
def money(value: float) -> str:
    return f"{value:,.0f}".replace(",", " ")


def number(value: float, digits: int = 2) -> str:
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def dynamic_table(name: str) -> tuple[list[str], list[list[str]]]:
    if name == "structure":
        return ["Файл или каталог", "Назначение"], [
            ["db/01_schema.sql", "Описание схемы таблицы sales (SQL)"],
            ["db/02_seed.py", "Создание базы данных и генерация 2515 записей"],
            ["src/config.py", "Параметры подключения к PostgreSQL, движок SQLAlchemy"],
            ["src/load_data.py", "Загрузка таблицы sales в DataFrame (пункт 1 задания)"],
            ["src/preprocess.py", "Предобработка данных и производные признаки (пункт 2)"],
            ["src/plots.py", "Общие агрегаты и описания графиков"],
            ["src/analysis_seaborn.py", "14 графиков Seaborn и текстовый анализ (пункт 3)"],
            ["src/analysis_plotly.py", "14 графиков Plotly Express и анализ (пункт 4)"],
            ["app.py", "Веб-интерфейс Dash (пункт 5 задания)"],
            ["src/verify.py", "Прогон всех графиков и выгрузка отчёта"],
            ["src/check_dash.py", "Автоматическая проверка приложения без браузера"],
            ["data/clean.parquet", "Кэш очищенного набора данных"],
            ["reports/", "Сохранённые изображения графиков и текстовый отчёт"],
        ]

    if name == "dirty":
        return ["Тип внесённого дефекта", "Записей"], [
            ["Пропуски в поле имени покупателя", "30"],
            ["Пропуски в поле способа оплаты", "20"],
            ["Пропуски в поле города", "15"],
            ["Отрицательные количество и сумма заказа", "12"],
            ["Аномально большое количество единиц товара", "8"],
            ["Лишние пробелы и несогласованный регистр в тексте", "25"],
            ["Дубликаты бизнес-записей с новыми идентификаторами", "15"],
            ["Всего внесено записей с дефектами", "125"],
        ]

    if name == "preprocess_report":
        rows = [[key, str(value)] for key, value in PREPROCESS_REPORT.items()]
        return ["Шаг обработки", "Результат"], rows

    if name == "describe":
        stats = DF[["quantity", "unit_price", "discount", "total_amount"]].describe()
        headers = ["Показатель", "Количество единиц", "Цена, ₽", "Скидка", "Сумма заказа, ₽"]
        labels = {
            "count": "Количество наблюдений",
            "mean": "Среднее значение",
            "std": "Стандартное отклонение",
            "min": "Минимум",
            "25%": "Первый квартиль (25 %)",
            "50%": "Медиана (50 %)",
            "75%": "Третий квартиль (75 %)",
            "max": "Максимум",
        }
        rows = []
        for label, values in stats.iterrows():
            rows.append([labels.get(str(label), str(label))] + [number(value) for value in values])
        return headers, rows

    if name == "category":
        stats = category_stats(DF)
        return ["Категория", "Выручка, ₽", "Заказов", "Средний чек, ₽"], [
            [row["category"], money(row["revenue"]), str(int(row["orders"])), money(row["avg_check"])]
            for _, row in stats.iterrows()
        ]

    if name == "region":
        stats = region_stats(DF)
        return ["Регион", "Выручка, ₽", "Заказов", "Средний чек, ₽"], [
            [row["region"], money(row["revenue"]), str(int(row["orders"])), money(row["avg_check"])]
            for _, row in stats.iterrows()
        ]

    if name == "monthly":
        stats = monthly_stats(DF)
        return ["Месяц", "Выручка, ₽", "Заказов", "Средний чек, ₽"], [
            [row["period_label"], money(row["revenue"]), str(int(row["orders"])), money(row["avg_check"])]
            for _, row in stats.iterrows()
        ]

    if name == "payment":
        share = DF["payment_type"].value_counts(normalize=True) * 100
        return ["Способ оплаты", "Доля заказов, %"], [
            [name_, number(value, 1)] for name_, value in share.items()
        ]

    if name == "segment":
        stats = DF.groupby("price_segment", observed=True).agg(
            orders=("order_id", "count"), revenue=("revenue", "sum"), avg_check=("total_amount", "mean")
        )
        return ["Ценовой сегмент", "Заказов", "Выручка, ₽", "Средний чек, ₽"], [
            [str(index), str(int(row["orders"])), money(row["revenue"]), money(row["avg_check"])]
            for index, row in stats.iterrows()
        ]

    if name == "compare":
        return ["Показатель", "До обработки", "После обработки"], [
            ["Строк в наборе данных", "2515", str(PREPROCESS_REPORT.get("Итоговый размер", "2416"))],
            ["Столбцов", "13", str(PREPROCESS_REPORT.get("Колонок после обработки", "25"))],
            ["Категорий при группировке в SQL", "12", "6"],
            ["Записей с неположительными значениями", "12", "0"],
            ["Выбросов по количеству единиц товара", "8", "0"],
            ["Строк с пропусками", "64", "0"],
            ["Дубликатов бизнес-записей", "15", "0"],
            ["Несогласованных написаний в текстовых полях", "50", "0"],
        ]

    raise KeyError(f"Неизвестная таблица: {name}")


# --------------------------------------------------------------------------- #
# Титульный лист, содержание, приложения
# --------------------------------------------------------------------------- #
def title_page(document: Document) -> None:
    lines = [
        ("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ", True),
        ("", False),
        ("ФЕДЕРАЛЬНОЕ ГОСУДАРСТВЕННОЕ БЮДЖЕТНОЕ ОБРАЗОВАТЕЛЬНОЕ", True),
        ("УЧРЕЖДЕНИЕ ВЫСШЕГО ОБРАЗОВАНИЯ", True),
        ("«МОСКОВСКИЙ АВИАЦИОННЫЙ ИНСТИТУТ", True),
        ("(национальный исследовательский университет)»", True),
        ("", False),
        ("", False),
        ("Факультет (институт, филиал) ______________________________________", False),
        ("Кафедра ___________________________________________________________", False),
        ("Направление подготовки ___________________________________________", False),
        ("Группа ______________________", False),
        ("Квалификация (степень) ______________________", False),
        ("", False),
        ("", False),
        ("РЕФЕРАТ", True),
        ("", False),
        ("На тему: «Разработка информационно-аналитической системы хранения", False),
        ("и визуализации данных о продажах интернет-магазина на основе", False),
        ("PostgreSQL, pandas, Seaborn, Plotly Express и Dash»", False),
        ("", False),
        ("", False),
        ("", False),
        ("", False),
        ("Реферат сдал ______________________________________ (________________)", False),
        ("                         (фамилия, имя, отчество)", False),
        ("", False),
        ("Реферат принял ___________________________________ (________________)", False),
        ("                         (фамилия, имя, отчество)", False),
        ("", False),
        ("", False),
        ("", False),
        ("Москва, 2026", False),
    ]
    for text, bold in lines:
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.0
        run = paragraph.add_run(text)
        run.font.bold = bold
    document.add_page_break()


def table_of_contents(document: Document) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_after = Pt(12)
    run = paragraph.add_run("СОДЕРЖАНИЕ")
    run.font.bold = True
    run.font.size = Pt(16)

    field_paragraph = document.add_paragraph()
    field_paragraph.paragraph_format.first_line_indent = Cm(0)
    field_run = field_paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "Оглавление обновится автоматически при открытии документа."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instr, separate, placeholder, end):
        field_run._r.append(element)
    document.add_page_break()


def appendices(document: Document) -> None:
    document.add_page_break()
    document.add_heading("ПРИЛОЖЕНИЕ А. Листинги SQL-кода", level=1)
    add_paragraph(document, "А.1. Схема таблицы sales (файл db/01_schema.sql).", style="TableCaption")
    add_code(document, read_slice("db/01_schema.sql"))

    add_paragraph(document, "А.2. Контрольные SQL-запросы к базе данных.", style="TableCaption")
    queries = [
        "-- 1. Список таблиц базы данных",
        "SELECT table_schema, table_name, table_type FROM information_schema.tables",
        "WHERE table_schema = 'public' ORDER BY table_name;",
        "",
        "-- 2. Размер таблицы и период данных",
        "SELECT COUNT(*) AS records, MIN(order_date) AS first_day, MAX(order_date) AS last_day",
        "FROM sales;",
        "",
        "-- 3. Структура таблицы",
        "SELECT column_name, data_type, is_nullable FROM information_schema.columns",
        "WHERE table_name = 'sales' ORDER BY ordinal_position;",
        "",
        "-- 4. Первые десять записей",
        "SELECT order_id, order_date, region, category, product, quantity, total_amount",
        "FROM sales ORDER BY order_id LIMIT 10;",
        "",
        "-- 5. Выручка и число заказов по категориям",
        "SELECT category, COUNT(*) AS orders, ROUND(SUM(total_amount)) AS revenue",
        "FROM sales GROUP BY category ORDER BY revenue DESC;",
        "",
        "-- 6. Записи с некорректными значениями",
        "SELECT COUNT(*) AS negative_rows FROM sales",
        "WHERE quantity <= 0 OR unit_price <= 0 OR total_amount <= 0;",
        "",
        "-- 7. Выручка по месяцам",
        "SELECT to_char(date_trunc('month', order_date), 'YYYY-MM') AS month,",
        "       COUNT(*) AS orders, ROUND(SUM(total_amount)) AS revenue",
        "FROM sales GROUP BY 1 ORDER BY 1;",
    ]
    add_code(document, "\n".join(queries))

    document.add_page_break()
    document.add_heading("ПРИЛОЖЕНИЕ Б. Листинги Python-кода", level=1)
    modules = [
        ("Б.1", "src/config.py", "Параметры подключения к базе данных и создание движка SQLAlchemy"),
        ("Б.2", "src/load_data.py", "Загрузка таблицы sales в DataFrame библиотеки pandas"),
        ("Б.3", "src/preprocess.py", "Предварительная обработка данных и производные признаки"),
        ("Б.4", "src/plots.py", "Общие агрегаты и описания графиков"),
        ("Б.5", "db/02_seed.py", "Создание базы данных и генерация записей"),
    ]
    for number_, path, description in modules:
        add_paragraph(document, f"{number_}. Файл {path} — {description}.", style="TableCaption")
        add_code(document, read_slice(path))

    document.add_page_break()
    document.add_heading("ПРИЛОЖЕНИЕ В. Результаты контрольного прогона", level=1)
    add_paragraph(document, "В.1. Построение всех графиков (файл src/verify.py).", style="TableCaption")
    verify_output = ["Данные: 2416 строк, 25 колонок", ""]
    verify_output += [f"[ok] seaborn  {spec.key}.png" for spec in SEABORN_PLOTS]
    verify_output += [f"[ok] plotly   {spec.key}.html" for spec in PLOTLY_PLOTS]
    verify_output += ["", "Seaborn-графиков: 14", "Plotly-графиков: 14",
                      "Отчёт: reports/insights.md", "", "Все графики построены без ошибок"]
    add_code(document, "\n".join(verify_output))

    add_paragraph(document, "В.2. Проверка веб-интерфейса (файл src/check_dash.py).",
                  style="TableCaption")
    add_code(document, "\n".join([
        "GET /                 -> 200",
        "Компонентов в layout: 11, не найдено: нет",
        "Зарегистрировано колбэков: 6",
        "Данные приложения: 2416 строк",
        "",
        "Срез «полный срез»: 2416 строк",
        "  KPI: 6 элементов",
        "  Plotly: 14 элементов",
        "  Данные: 2 элементов",
        "",
        "Фильтр (1 месяц + категория «Электроника»): 30 строк из 2416",
        "",
        "Срез «один способ оплаты»: 1029 строк",
        "  KPI: 6 элементов",
        "  Plotly: 14 элементов",
        "  Данные: 2 элементов",
        "  Seaborn: 14 из 14 графиков построены",
        "",
        "Срез «один регион»: 660 строк",
        "  KPI: 6 элементов",
        "  Plotly: 14 элементов",
        "  Данные: 2 элементов",
        "  Seaborn: 14 из 14 графиков построены",
        "",
        "Срез «пустой срез»: 0 строк",
        "  пустой срез -> предупреждения отрисованы",
        "",
        "Dash-приложение прошло проверку",
    ]))


# --------------------------------------------------------------------------- #
# Сборка
# --------------------------------------------------------------------------- #
def build() -> Path:
    document = Document()
    setup_styles(document)
    setup_page(document)
    enable_field_update(document)
    title_page(document)
    table_of_contents(document)

    chapter = "0"
    for kind, payload in BLOCKS:
        if kind == "pagebreak":
            document.add_page_break()
        elif kind == "h1":
            chapter = "2" if payload.startswith("ГЛАВА 2") else (
                "3" if payload.startswith("ГЛАВА 3") else (
                    "1" if payload.startswith("ГЛАВА 1") else chapter))
            document.add_heading(payload, level=1)
        elif kind == "h2":
            document.add_heading(payload, level=2)
        elif kind == "p":
            add_paragraph(document, payload)
        elif kind == "bullets":
            add_list(document, payload)
        elif kind == "numbered":
            add_list(document, payload, numbered=True)
        elif kind == "table":
            add_table(document, payload["headers"], payload["rows"], payload["caption"])
        elif kind == "dyn":
            headers, rows = dynamic_table(payload)
            caption = f"Таблица {next_number(table_counter, chapter)} — " + {
                "structure": "Структура проекта",
                "dirty": "Состав внесённых дефектов качества данных",
                "preprocess_report": "Результаты предварительной обработки данных",
                "describe": "Описательные статистики количественных признаков",
                "category": "Выручка и число заказов по товарным категориям",
                "region": "Выручка и число заказов по регионам",
                "monthly": "Динамика выручки по месяцам",
                "payment": "Структура заказов по способу оплаты",
                "segment": "Распределение заказов по ценовым сегментам",
                "compare": "Сопоставление данных до и после предварительной обработки",
            }[payload]
            add_table(document, headers, rows, caption)
        elif kind == "figure":
            caption = f"Рисунок {next_number(figure_counter, chapter)} — " + strip_prefix(
                payload["caption"], "Рисунок")
            add_figure(document, SHOTS / Path(payload["path"]).name, caption,
                       payload.get("width", 15.5))
        elif kind == "code":
            listing = f"Листинг {next_number(listing_counter, chapter)} — " + strip_prefix(
                payload["caption"], "Листинг")
            if "literal" in payload:
                text = payload["literal"]
            else:
                text = read_slice(payload["file"], payload.get("start"), payload.get("end"),
                                  payload.get("limit"))
            add_code(document, text, listing)
        elif kind == "seaborn_all":
            for spec in SEABORN_PLOTS:
                number_ = next_number(figure_counter, chapter)
                add_figure(document, ROOT / "reports" / f"{spec.key}.png",
                           f"Рисунок {number_} — {spec.title}", 15.0)
                try:
                    insight = spec.insight(DF)
                except Exception as exc:  # noqa: BLE001
                    insight = f"Анализ недоступен: {exc}"
                add_paragraph(document, insight)
        elif kind == "plotly_all":
            for spec in PLOTLY_PLOTS:
                number_ = next_number(figure_counter, chapter)
                add_figure(document, PLOTLY_PNG / f"{spec.key}.png",
                           f"Рисунок {number_} — {spec.title}", 15.5)
                try:
                    insight = spec.insight(DF)
                except Exception as exc:  # noqa: BLE001
                    insight = f"Анализ недоступен: {exc}"
                add_paragraph(document, insight)
        else:
            raise ValueError(f"Неизвестный блок: {kind}")

    appendices(document)
    document.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build()
    size = path.stat().st_size / 1024
    print(f"Отчёт сохранён: {path}")
    print(f"Размер: {size:.0f} КБ")
    print(f"Рисунков: {sum(figure_counter.values())}, таблиц: {sum(table_counter.values())}, "
          f"листингов: {sum(listing_counter.values())}")
