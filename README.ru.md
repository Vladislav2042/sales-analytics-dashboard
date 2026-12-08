[English](README.md) | **Русский**

# Дашборд аналитики продаж

Комплексный проект по анализу данных: данные о продажах интернет-магазина хранятся в **PostgreSQL**,
загружаются в **pandas**, очищаются и обогащаются, анализируются с помощью **14 фигур Seaborn** и
**14 фигур Plotly Express**, а затем отображаются в веб-приложении на **Dash** с фильтрами, KPI и
экспортом в CSV. Текстовый результат — технический отчёт на 67 страниц с 38 рисунками и 10 таблицами —
генерируется из того же кода с помощью `python-docx`.

Учебный курсовой проект, приведённый в порядок для публикации. Оригинальное русское описание сохранено в
[`docs/README_orig.md`](docs/README_orig.md); данный файл — русский перевод этого обзора.

## Что входит в проект

| Требование | Реализация |
|---|---|
| Таблица в PostgreSQL более чем на 1000 строк, загружаемая в DataFrame | таблица `sales`, 2500 записей, чтение через SQLAlchemy |
| Предобработка с помощью pandas | 7 шагов очистки + 12 производных признаков, отчёт в машиночитаемом виде |
| От 10 до 15 графиков Seaborn с анализом | 14 графиков + письменные выводы |
| От 10 до 15 графиков Plotly Express с анализом | 14 интерактивных графиков + письменные выводы |
| Локальный веб-интерфейс | приложение Dash: 4 вкладки, фильтры, панель KPI, все 28 графиков |

## Данные

Таблица `sales` генерируется с фиксированным seed, поэтому каждый запуск воспроизводим: 2500 базовых
записей плюс 15 намеренных дубликатов за период 2024-01-01 … 2025-06-30, с сезонностью, достигающей пика в
ноябре–декабре, 8 регионов, 6 категорий, 30 товаров, 5 способов оплаты и 5 статусов заказа.

Около 125 записей намеренно испорчены — пропущенные значения, дубликаты, отрицательные количества, выбросы
по количеству, лишние пробелы и разный регистр в текстовых полях. Найти и исправить именно эти дефекты —
и есть задача этапа предобработки, и каждое исправление подсчитывается в `data/preprocess_report.json` и
отображается на вкладке *Data* в приложении.

## Архитектура

```
PostgreSQL ──SQLAlchemy──► src/load_data.py ──► src/preprocess.py ──► data/clean.parquet
                                                                          │
                       ┌──────────────────────────────────────────────────┤
                       ▼                                                  ▼
            src/analysis_seaborn.py                            src/analysis_plotly.py
                       └──────────────► app.py (Dash) ◄───────────────────┘
                                    tools/build_report.py ──► docs/report_full.docx
```

`src/config.py` читает файл `.env`, создаёт движок SQLAlchemy и определяет каталоги для выходных файлов.

## Приложение Dash

* **Overview** — карточки KPI (выручка, средняя стоимость заказа, клиенты, топовая категория, топовый
  регион, средняя скидка), ключевые выводы и четыре основных фигуры Plotly.
* **Plotly Express (14)** — нативные интерактивные графики `dcc.Graph`: гистограмма + ящик с усами, ящик с
  усами, скрипичная диаграмма, столбчатая диаграмма, линейный график, диаграмма рассеяния, кольцевая
  диаграмма, древовидная карта, sunburst, тепловая карта плотности, `imshow` корреляций, площадная
  диаграмма, ECDF, параллельные категории.
* **Seaborn (14)** — те же вопросы, отрисованные статически через Matplotlib/Seaborn
  (histplot, boxplot, violinplot, countplot, barplot, heatmap, scatterplot, lineplot, regplot,
  stripplot, jointplot, catplot, pairplot, clustermap), с кэшированием по комбинации фильтров.
* **Data** — срез данных из PostgreSQL с сортировкой и поиском, экспорт в CSV, отчёт о предобработке и
  описательная статистика.

Четыре фильтра (период, категория, регион, способ оплаты) пересчитывают KPI, обе вкладки с графиками и
таблицу; кнопка сброса возвращает полный срез данных.

## Генерация отчёта

`tools/build_report.py` собирает документ Word: титульный лист, оглавление, введение, три главы,
заключение, список источников и три приложения с полными листингами исходного кода. Рисунки генерируются
скриптом `tools/make_assets.py` (результаты SQL-запросов, схемы, экспорт Plotly через Kaleido), а текстовая
часть хранится в `tools/report_content.py`. `tools/check_report.py` проверяет структуру и объём.

## Структура

```
sales-analytics-dashboard/
├─ app.py                     # Dash application
├─ src/
│  ├─ config.py               # .env -> SQLAlchemy engine, paths
│  ├─ load_data.py            # PostgreSQL -> DataFrame
│  ├─ preprocess.py           # cleaning + feature engineering
│  ├─ plots.py                # shared chart specifications and aggregates
│  ├─ analysis_seaborn.py     # 14 static figures
│  ├─ analysis_plotly.py      # 14 interactive figures
│  ├─ verify.py               # renders everything, dumps PNG/HTML/insights.md
│  └─ check_dash.py           # headless smoke test of the Dash app
├─ db/
│  ├─ 01_schema.sql           # sales table DDL
│  └─ 02_seed.py              # creates the database and generates 2500 records
├─ tools/                     # report assembly and asset generation
├─ data/                      # clean.parquet + preprocess_report.json (generated)
├─ docs/                      # report, insights, original README
└─ requirements.txt
```

## Быстрый старт

Требования: Windows/Linux, Python 3.10+, запущенный PostgreSQL 16 на `localhost:5432`.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Параметры подключения берутся из `.env` (скопируйте `.env.example`):

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=shop_analytics
DB_USER=postgres
DB_PASSWORD=
```

Затем по порядку:

```bash
python db\02_seed.py        # creates shop_analytics, the sales table and 2500 records
python src\load_data.py     # PostgreSQL -> DataFrame
python src\preprocess.py    # cleaning + 12 features -> data/clean.parquet
python src\verify.py        # all 28 charts + textual insights -> reports/
python app.py               # http://127.0.0.1:8050
```

Проверка без браузера (headless): `python src\check_dash.py`.

## Замечания и ограничения

* Набор данных синтетический по замыслу — здесь упражнение состоит в конвейере, а не в бизнес-выводах.
* Сгенерированные каталоги `data/`, `reports/` и отчёт Word исключены из системы контроля версий;
  закоммиченный `docs/report_full.docx` — это отрендеренный образец результата.
* PostgreSQL — жёсткая зависимость: этап загрузки намеренно не заменяется заглушкой на SQLite.
* Колбэки Dash пересчитывают агрегаты при каждом изменении фильтра; на 2500 строках это мгновенно, а на
  миллионах потребовалась бы предварительная агрегация.

## Стек

Python 3.10+ · PostgreSQL · SQLAlchemy · pandas · NumPy · Seaborn · Matplotlib · Plotly · Dash ·
Bootstrap Components · python-docx · Kaleido · python-dotenv · Faker
