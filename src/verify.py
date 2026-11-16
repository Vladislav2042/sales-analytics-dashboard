"""Проверка всех графиков и выгрузка отчёта.

Запуск:
    .venv\\Scripts\\python.exe src\\verify.py                # из parquet-кэша
    .venv\\Scripts\\python.exe src\\verify.py --from-db      # пересобрать из PostgreSQL

Результат: reports/<key>.png (Seaborn), reports/<key>.html (Plotly),
reports/insights.md (текстовый анализ). Возвращает код 1, если график упал.
"""

from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.analysis_plotly import PLOTLY_PLOTS  # noqa: E402
from src.analysis_seaborn import SEABORN_PLOTS, close  # noqa: E402
from src.config import REPORTS_DIR, ensure_dirs  # noqa: E402
from src.preprocess import load_or_build, load_report, preprocess  # noqa: E402


def build_dataframe(from_db: bool, refresh: bool):
    if from_db:
        from src.load_data import load_sales

        clean, _ = preprocess(load_sales())
        return clean
    return load_or_build(refresh=refresh)


def main() -> int:
    parser = argparse.ArgumentParser(description="Прогон всех графиков проекта")
    parser.add_argument("--from-db", action="store_true", help="пересобрать данные из PostgreSQL")
    parser.add_argument("--refresh", action="store_true", help="игнорировать parquet-кэш")
    args = parser.parse_args()

    ensure_dirs()
    df = build_dataframe(args.from_db, args.refresh)
    print(f"Данные: {len(df)} строк, {df.shape[1]} колонок\n")

    results: list[tuple[str, str, str, str]] = []
    errors: list[tuple[str, str]] = []

    for spec in SEABORN_PLOTS:
        try:
            figure = spec.builder(df)
            path = REPORTS_DIR / f"{spec.key}.png"
            figure.savefig(path, dpi=110, bbox_inches="tight", facecolor="white")
            close(figure)
            results.append(("Seaborn", spec.title, spec.insight(df), path.name))
            print(f"[ok] seaborn  {path.name}")
        except Exception as exc:  # noqa: BLE001 - нужен полный отчёт по всем графикам
            errors.append((spec.key, repr(exc)))
            traceback.print_exc()

    for spec in PLOTLY_PLOTS:
        try:
            figure = spec.builder(df)
            path = REPORTS_DIR / f"{spec.key}.html"
            figure.write_html(path, include_plotlyjs="cdn")
            results.append(("Plotly Express", spec.title, spec.insight(df), path.name))
            print(f"[ok] plotly   {path.name}")
        except Exception as exc:  # noqa: BLE001
            errors.append((spec.key, repr(exc)))
            traceback.print_exc()

    lines = [
        "# Анализ данных о продажах интернет-магазина",
        "",
        "Источник: PostgreSQL, таблица `sales` (пункт 1 ТЗ). "
        f"Записей после предобработки: {len(df)} (пункт 2 ТЗ).",
        "",
    ]
    report = load_report()
    if report:
        lines += ["## Предобработка данных (пункт 2 ТЗ)", ""]
        lines += [f"- **{key}**: {value}" for key, value in report.items()]
        lines += [""]

    for library, header in (("Seaborn", "пункт 3 ТЗ"), ("Plotly Express", "пункт 4 ТЗ")):
        entries = [item for item in results if item[0] == library]
        lines += [f"## Графики {library} ({header}) — {len(entries)} шт.", ""]
        for _, title, insight, filename in entries:
            lines += [f"### {title}", ""]
            lines += [f"![{title}]({filename})" if library == "Seaborn" else f"[Открыть интерактивный график]({filename})", ""]
            lines += [insight, ""]

    insights_path = REPORTS_DIR / "insights.md"
    insights_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"\nSeaborn-графиков: {len([r for r in results if r[0] == 'Seaborn'])}")
    print(f"Plotly-графиков: {len([r for r in results if r[0] == 'Plotly Express'])}")
    print(f"Отчёт: {insights_path}")

    if errors:
        print(f"\nОШИБКИ ({len(errors)}):")
        for key, message in errors:
            print(f"  - {key}: {message}")
        return 1

    print("\nВсе графики построены без ошибок")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
