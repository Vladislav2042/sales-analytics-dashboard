"""Проверка Dash-приложения без браузера.

Проверяет: HTTP-ответ сервера, наличие ключевых компонентов в layout,
регистрацию колбэков и логику построения блоков интерфейса (KPI, вкладки
Plotly/Seaborn/Данные) на полном, узком и пустом срезе данных.

Запуск:  .venv\\Scripts\\python.exe src\\check_dash.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

import app as dash_app  # noqa: E402
from src.analysis_seaborn import SEABORN_PLOTS, close  # noqa: E402

REQUIRED_IDS = {
    "filter-dates", "filter-category", "filter-region", "filter-payment",
    "btn-reset", "kpi-row", "overview-tab-content", "plotly-tab-content",
    "seaborn-tab-content", "data-tab-content", "tabs",
}


def collect_ids(node, found: set[str]) -> set[str]:
    if isinstance(node, dict):
        node_id = node.get("id")
        if isinstance(node_id, str):
            found.add(node_id)
        for value in node.values():
            collect_ids(value, found)
    elif isinstance(node, (list, tuple)):
        for item in node:
            collect_ids(item, found)
    return found


def check_slice(label: str, df: pd.DataFrame, failures: list[str], render_seaborn: bool) -> None:
    """Строит все блоки интерфейса для среза данных и проверяет графики."""
    print(f"\nСрез «{label}»: {len(df)} строк")
    if df.empty:
        for name, block in (
            ("KPI", dash_app.build_kpi(df)),
            ("Plotly", dash_app.build_plotly_tab(df)),
            ("Seaborn", dash_app.build_seaborn_tab(df, (label,))),
            ("Данные", dash_app.build_data_tab(df)),
        ):
            if len(block) != 1:
                failures.append(f"{label}: пустой срез должен давать одно предупреждение ({name})")
        print("  пустой срез -> предупреждения отрисованы")
        return

    for name, block in (
        ("KPI", dash_app.build_kpi(df)),
        ("Plotly", dash_app.build_plotly_tab(df)),
        ("Данные", dash_app.build_data_tab(df)),
    ):
        if not block:
            failures.append(f"{label}: блок «{name}» пустой")
        print(f"  {name}: {len(block)} элементов")

    if not render_seaborn:
        return

    broken = 0
    for spec in SEABORN_PLOTS:
        try:
            close(spec.builder(df))
            spec.insight(df)
        except Exception as exc:  # noqa: BLE001
            broken += 1
            failures.append(f"{label}: seaborn «{spec.key}» — {exc!r}")
    print(f"  Seaborn: {len(SEABORN_PLOTS) - broken} из {len(SEABORN_PLOTS)} графиков построены")


def main() -> int:
    failures: list[str] = []
    client = dash_app.server.test_client()

    response = client.get("/")
    print(f"GET /                 -> {response.status_code}")
    if response.status_code != 200:
        failures.append("главная страница не отдаётся")

    layout_response = client.get("/_dash-layout")
    if layout_response.status_code != 200:
        failures.append("layout недоступен")
        found_ids: set[str] = set()
    else:
        found_ids = collect_ids(layout_response.get_json(), set())

    missing = REQUIRED_IDS - found_ids
    print(f"Компонентов в layout: {len(found_ids)}, не найдено: {sorted(missing) or 'нет'}")
    if missing:
        failures.append(f"нет компонентов: {sorted(missing)}")

    callbacks = len(dash_app.app.callback_map)
    print(f"Зарегистрировано колбэков: {callbacks}")
    if callbacks < 5:
        failures.append("зарегистрировано меньше 5 колбэков")

    df = dash_app.DF
    print(f"Данные приложения: {len(df)} строк")

    check_slice("полный срез", df, failures, render_seaborn=False)

    # Проверка фильтрации: один месяц и одна категория.
    first_day = df["order_date"].min()
    month_start = first_day.strftime("%Y-%m-%d")
    month_end = (first_day + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")
    category = str(df["category"].astype(str).iloc[0])
    narrowed = dash_app.filter_df(month_start, month_end, [category], [], [])
    print(f"\nФильтр (1 месяц + категория «{category}»): {len(narrowed)} строк из {len(df)}")
    if narrowed.empty:
        failures.append("фильтрация по месяцу и категории вернула пустой результат")
    elif narrowed["category"].astype(str).nunique() != 1:
        failures.append("фильтр по категории не работает")
    else:
        dash_app.build_kpi(narrowed)
        dash_app.build_plotly_tab(narrowed)
        dash_app.build_data_tab(narrowed)

    # Узкие срезы, на которых легче всего получить ошибку группировок.
    payment = str(df["payment_type"].astype(str).value_counts().index[0])
    region = str(df["region"].astype(str).value_counts().index[0])
    check_slice(
        "один способ оплаты",
        dash_app.filter_df(None, None, [], [], [payment]),
        failures,
        render_seaborn=True,
    )
    check_slice(
        "один регион",
        dash_app.filter_df(None, None, [], [region], []),
        failures,
        render_seaborn=True,
    )
    check_slice(
        "один товар за один день",
        dash_app.filter_df(month_start, month_start, [category], [region], []),
        failures,
        render_seaborn=False,
    )
    check_slice(
        "пустой срез",
        dash_app.filter_df("1990-01-01", "1990-01-02", [], [], []),
        failures,
        render_seaborn=False,
    )

    if failures:
        print("\nОШИБКИ:")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print("\nDash-приложение прошло проверку")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
