"""Конфигурация проекта: параметры подключения к PostgreSQL и рабочие каталоги."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"

load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    dbname: str
    user: str
    password: str

    @property
    def sqlalchemy_url(self) -> str:
        auth = quote_plus(self.user)
        if self.password:
            auth += f":{quote_plus(self.password)}"
        return f"postgresql+psycopg://{auth}@{self.host}:{self.port}/{self.dbname}"

    def connect_kwargs(self) -> dict[str, object]:
        kwargs: dict[str, object] = {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "dbname": self.dbname,
        }
        if self.password:
            kwargs["password"] = self.password
        return kwargs


def get_settings() -> Settings:
    return Settings(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME", "shop_analytics"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "") or "",
    )


def get_engine() -> Engine:
    """SQLAlchemy-движок к БД проекта (пароль берётся из .env)."""
    return create_engine(get_settings().sqlalchemy_url, pool_pre_ping=True)


def ensure_dirs() -> None:
    for directory in (DATA_DIR, REPORTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
