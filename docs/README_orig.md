# Анализ продаж интернет-магазина (PostgreSQL + pandas + Seaborn + Plotly + Dash)

Учебный проект по файлу `ТЗ`: данные о продажах интернет-магазина хранятся в PostgreSQL,
загружаются в pandas DataFrame, обрабатываются, анализируются графиками Seaborn и
Plotly Express, а результат выводится в веб-интерфейсе Dash.

## Соответствие пунктам ТЗ

| Пункт ТЗ | Что сделано | Где смотреть |
|---|---|---|
| 1. Таблица в PostgreSQL > 1000 записей + загрузка в DataFrame | таблица `sales`, 2500+ записей, чтение в DataFrame | `db/01_schema.sql`, `db/02_seed.py`, `src/load_data.py` |
| 2. Предобработка средствами pandas | 7 шагов очистки + 12 производных признаков, отчёт | `src/preprocess.py`, `data/preprocess_report.json` |
| 3. 10–15 графиков Seaborn + анализ | 14 графиков + текстовые выводы | `src/analysis_seaborn.py`, вкладка «Seaborn» |
| 4. 10–15 графиков Plotly Express + анализ | 14 интерактивных графиков + текстовые выводы | `src/analysis_plotly.py`, вкладка «Plotly Express» |
| 5. Веб-интерфейс Dash локально в браузере | 4 вкладки, фильтры, KPI, все 28 графиков внутри | `app.py` → http://127.0.0.1:8050 |

## Структура проекта

```
PythonProject/
├─ ТЗ                     исходное задание
├─ PLAN.md                пошаговый план реализации
├─ app.py                 веб-интерфейс Dash (пункт 5 ТЗ)
├─ requirements.txt       зависимости
├─ .env                   параметры подключения к PostgreSQL
├─ db/
│  ├─ 01_schema.sql       DDL таблицы sales
│  └─ 02_seed.py          создание БД и генерация 2500 записей
├─ src/
│  ├─ config.py           чтение .env, SQLAlchemy engine, каталоги
│  ├─ load_data.py        загрузка sales в pandas DataFrame (пункт 1 ТЗ)
│  ├─ preprocess.py       предобработка и признаки (пункт 2 ТЗ)
│  ├─ plots.py            описания графиков и общие агрегаты
│  ├─ analysis_seaborn.py 14 графиков Seaborn (пункт 3 ТЗ)
│  ├─ analysis_plotly.py  14 графиков Plotly Express (пункт 4 ТЗ)
│  ├─ verify.py           прогон всех графиков, выгрузка PNG/HTML/insights.md
│  └─ check_dash.py       проверка Dash без браузера
├─ data/                  clean.parquet + preprocess_report.json (создаются)
├─ reports/               PNG, HTML, insights.md, stats_dump.txt (создаются)
│  ├─ shots/              изображения для отчёта: выводы SQL-запросов и схемы
│  └─ plotly_png/         графики Plotly Express, экспортированные в PNG
├─ tools/
│  ├─ build_report.py     сборка отчёта в Word
│  ├─ report_content.py   текст отчёта
│  ├─ make_assets.py      изображения для отчёта (SQL-выводы, схемы, PNG Plotly)
│  ├─ stats_dump.py       выгрузка статистик для анализа
│  ├─ check_report.py     проверка структуры и объёма отчёта
│  ├─ inspect_docx.py     разбор структуры docx-файла
│  └─ sandbox_patch/      обход ограничений файлового sandbox при установке pip
└─ Отчет_анализ_продаж_интернет_магазина.docx   готовый отчёт (создаётся)
```

## Требования

* Windows, Python 3.10+ (проверено на 3.14)
* PostgreSQL 16, сервер запущен, доступ к БД по `localhost:5432`

## Установка

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Если `venv` создаётся без pip (в изолированном окружении), выполните:

```powershell
python -m venv --without-pip .venv
$env:DSH_TEMP_PATCH='1'; $env:PYTHONPATH="$PWD\tools\sandbox_patch"; $env:TMP="$PWD\.tmp"; $env:TEMP=$env:TMP
.venv\Scripts\python.exe -m ensurepip --upgrade
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Параметры подключения задаются в `.env` (образец — `.env.example`):

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=shop_analytics
DB_USER=postgres
DB_PASSWORD=
```

## Порядок запуска

```powershell
# 1. База данных и данные (пункт 1 ТЗ): создаст БД shop_analytics, таблицу sales и 2500 записей
.venv\Scripts\python.exe db\02_seed.py

# 2. Загрузка в DataFrame + предобработка (пункты 1-2 ТЗ)
.venv\Scripts\python.exe src\load_data.py
.venv\Scripts\python.exe src\preprocess.py

# 3. Все 28 графиков + текстовый анализ -> reports/
.venv\Scripts\python.exe src\verify.py

# 4. Веб-интерфейс (пункт 5 ТЗ) -> http://127.0.0.1:8050
.venv\Scripts\python.exe app.py
```

Проверка без браузера: `.venv\Scripts\python.exe src\check_dash.py`.

## Отчёт в формате Word

Готовый отчёт (`Отчет_анализ_продаж_интернет_магазина.docx`, около 67 страниц) содержит
титульный лист по образцу, содержание, введение, три главы, заключение, список
источников и три приложения с полными листингами: 38 рисунков (схемы, выводы
SQL-запросов, 14 графиков Seaborn, 14 графиков Plotly Express), 10 таблиц и
10 листингов кода с текстовым анализом результатов.

Пересборка отчёта:

```powershell
# 1. Изображения: выводы SQL-запросов, схемы, диаграмма очистки данных
.venv\Scripts\python.exe tools\make_assets.py

# 2. Графики Plotly Express в PNG (требуется установленный браузер Chrome)
.venv\Scripts\python.exe tools\make_assets.py --plotly

# 3. Сборка документа и проверка объёма
.venv\Scripts\python.exe tools\build_report.py
.venv\Scripts\python.exe tools\check_report.py
```

Оглавление в документе вставлено полем Word и обновляется автоматически при открытии
файла. Печать — стандартными средствами Word (Ctrl+P), формат A4, книжная ориентация,
поля: левое 3 см, правое 1,5 см, верхнее и нижнее по 2 см.

## Что показывает Dash

* **Обзор** — KPI (выручка, средний чек, клиенты, топ-категория, топ-регион, средняя скидка),
  ключевые выводы и 4 главных графика Plotly.
* **Plotly Express (14)** — нативные интерактивные графики `dcc.Graph`
  (histogram+box, box, violin, bar, line, scatter, donut, treemap, sunburst,
  density heatmap, imshow корреляций, area, ECDF, parallel categories).
* **Seaborn (14)** — те же данные в статике: PNG-рендер matplotlib/seaborn
  (histplot, boxplot, violinplot, countplot, barplot, heatmap, scatterplot, lineplot,
  regplot, stripplot, jointplot, catplot, pairplot, clustermap).
  Картинки кэшируются по комбинации фильтров.
* **Данные** — таблица записей из PostgreSQL с сортировкой, поиском и экспортом в CSV,
  отчёт предобработки и описательные статистики.

Фильтры (период, категория, регион, способ оплаты) пересчитывают KPI, обе вкладки
с графиками и таблицу. Кнопка «Сбросить фильтры» возвращает исходный срез.

## Данные

Таблица `sales` (2500 базовых записей + 15 дубликатов) генерируется с фиксированным seed:

* период: 2024-01-01 … 2025-06-30, с сезонностью (пик — ноябрь-декабрь);
* 8 регионов, 6 категорий, 30 товаров, 5 способов оплаты, 5 статусов заказа;
* ~125 записей намеренно «испорчены»: пропуски, дубликаты, отрицательные количества,
  выбросы по количеству, лишние пробелы и разный регистр в текстовых полях.

Именно эти дефекты находит и устраняет предобработка (пункт 2 ТЗ) — подробный отчёт
сохранён в `data/preprocess_report.json` и показан на вкладке «Данные».

## Примечание про tools/sandbox_patch

`python -m venv` создаёт временные каталоги с правами `0o700`. В изолированном окружении
разработки файловый брокер не может писать в такие каталоги, поэтому `ensurepip`/`pip`
падают с `PermissionError` на `pip-*.whl`. Модуль `tools/sandbox_patch/sitecustomize.py`
(подключается через `PYTHONPATH`, срабатывает только при `DSH_TEMP_PATCH=1`) убирает
параметр `mode` у `os.mkdir`. На обычную работу проекта вне sandbox он не влияет.
