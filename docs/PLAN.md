# План реализации проекта по ТЗ

Домен данных: **продажи интернет-магазина**. СУБД: **PostgreSQL 16** (уже установлена, localhost, trust-аутентификация).
Веб-интерфейс: **Dash + минимальный Bootstrap**, запуск локально в браузере.

## Что требуется по ТЗ

1. Таблица в PostgreSQL с > 1000 записей + загрузка в pandas DataFrame
2. Предобработка данных средствами pandas
3. 10–15 графиков Seaborn + анализ данных
4. 10–15 графиков Plotly Express + анализ данных
5. Dash-веб-интерфейс, запускаемый локально, со всеми графиками Seaborn и Plotly внутри

---

## Этап 0. Подготовка окружения

1. Проверить PostgreSQL и Python.
2. Создать venv и `requirements.txt`:
   `pandas, numpy, sqlalchemy, psycopg[binary], python-dotenv, seaborn, matplotlib, plotly, dash, dash-bootstrap-components, faker, pyarrow`.
3. Создать структуру проекта (см. ниже).

### Структура проекта

```
PythonProject/
├─ ТЗ
├─ PLAN.md
├─ README.md
├─ requirements.txt
├─ .env / .env.example      # параметры подключения к PostgreSQL
├─ .gitignore               # .venv, .env, __pycache__, data/, reports/
├─ db/
│  ├─ 01_schema.sql         # DDL таблицы sales
│  └─ 02_seed.py            # генерация 2500+ строк (Faker + numpy seed)
├─ src/
│  ├─ config.py             # чтение .env, SQLAlchemy engine
│  ├─ load_data.py          # п.1: SELECT → DataFrame
│  ├─ preprocess.py         # п.2: очистка + feature engineering
│  ├─ analysis_seaborn.py   # п.3: 14 графиков Seaborn + выводы
│  ├─ analysis_plotly.py    # п.4: 14 графиков Plotly Express + выводы
│  └─ verify.py             # прогон всех графиков, выгрузка в reports/
├─ data/
│  └─ clean.parquet         # кэш очищенного DataFrame
├─ reports/                 # PNG/HTML графиков + insights.md
└─ app.py                   # п.5: Dash-приложение
```

## Этап 1. База данных (п.1, часть A)

1. Таблица `sales`: `order_id`, `order_date`, `customer_name`, `region`, `city`, `category`,
   `product`, `quantity`, `unit_price`, `discount`, `total_amount`, `payment_type`, `status`.
2. `db/01_schema.sql`: `CREATE TABLE IF NOT EXISTS sales (...)`, типы `numeric(12,2)`, `date`, `varchar`,
   PK по `order_id`, индексы по `order_date`, `category`, `region`.
3. `db/02_seed.py`: создаёт БД `shop_analytics` (если нет), применяет схему, генерирует 2500 строк
   с фиксированным seed. Часть строк намеренно «грязные» (пропуски, дубликаты, отрицательные
   количества, выбросы) — чтобы предобработка (п.2) была содержательной.
4. Проверка: `SELECT COUNT(*) FROM sales;` → > 1000.

## Этап 2. Загрузка в pandas (п.1, часть B)

1. `.env` + `src/config.py`: строка подключения и `create_engine`, без хардкода пароля.
2. `src/load_data.py`: `pd.read_sql("SELECT * FROM sales", engine)`, лог «загружено N строк, M колонок».
3. Контроль: `df.shape`, `df.dtypes`, `df.head()`.

## Этап 3. Предобработка (п.2)

Каждый шаг — отдельная функция с логом «до/после»:

1. Пропуски (`isna`) → медиана/мода/дроп.
2. Дубликаты → удаление.
3. Типы: `order_date` → datetime, `quantity` → int, денежные `numeric` → float, категориальные → `category`.
4. Аномалии: IQR-фильтр по `total_amount`, отрицательные `quantity`/цены.
5. Feature engineering: `year`, `month`, `month_name`, `weekday`, `quarter`,
   `revenue = quantity*unit_price*(1-discount)`, `has_discount`.
6. Сохранение `data/clean.parquet`; сводка `describe()` — в README и во вкладку «Данные».

## Этап 4. Seaborn: 14 графиков (п.3)

Функции `fig_*() -> Figure` (результат возвращается, `plt.show()` не вызывается — нужно для Dash).
Реестр `SEABORN_PLOTS` с заголовком и текстовым выводом (анализом):

1. `histplot`+KDE — распределение суммы заказа
2. `boxplot` — сумма заказа по категориям
3. `violinplot` — распределение по регионам
4. `countplot` — заказы по способу оплаты
5. `barplot` — средний чек по категориям
6. `heatmap` — корреляции числовых признаков
7. `scatterplot` — количество × сумма, `hue=category`
8. `lineplot` — выручка по месяцам
9. `regplot` — сумма от количества
10. `stripplot` — скидка по статусу заказа
11. `jointplot` — quantity × total_amount с маргиналами
12. `catplot` — фасетно по регионам
13. `pairplot` — парные зависимости
14. `clustermap` — кластеризация регионов по метрикам

## Этап 5. Plotly Express: 14 графиков (п.4)

Функции `fig_*() -> go.Figure` и реестр `PLOTLY_PLOTS` (тоже с текстовыми выводами):

1. `histogram` 2. `box` 3. `violin` 4. `bar` 5. `line` 6. `scatter` 7. `donut`
8. `treemap` 9. `sunburst` 10. `density_heatmap` 11. `imshow` (корреляции) 12. `area`
13. `ecdf` 14. `parallel_categories`

## Этап 6. Dash-приложение (п.5)

1. `app.py`: `Dash(__name__)`, `dbc.themes.BOOTSTRAP`, `app.run(debug=True)`.
2. Вкладки: **Обзор** (KPI-карточки) / **Plotly Express** / **Seaborn** / **Данные** (DataTable + CSV).
3. Plotly — нативно через `dcc.Graph`; Seaborn — рендер в PNG (`Agg`, base64) через `html.Img`.
4. Фильтры: диапазон дат, категория, регион, способ оплаты; колбэки пересчитывают KPI,
   обе вкладки с графиками и таблицу.
5. Производительность: очищенный df из parquet-кэша, lru_cache на рендер Seaborn-PNG.
6. Запуск: `python app.py` → http://127.0.0.1:8050.

## Этап 7. Финализация и приёмка

1. `requirements.txt`, `README.md` (порядок запуска), `.env.example`, `.gitignore`.
2. `src/verify.py`: собирает все графики по фильтрам, сохраняет PNG/HTML в `reports/`,
   пишет `reports/insights.md`; падение любого графика — ошибка.
3. Чеклист приёмки:
   - [ ] таблица в PostgreSQL, `COUNT(*) > 1000`
   - [ ] DataFrame загружен из БД
   - [ ] предобработка задокументирована (до/после)
   - [ ] ≥10 графиков Seaborn + выводы
   - [ ] ≥10 графиков Plotly Express + выводы
   - [ ] Dash открывается на `127.0.0.1:8050`, все графики обеих библиотек внутри, фильтры работают
