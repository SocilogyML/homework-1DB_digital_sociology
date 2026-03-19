from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"

# Явно передаем путь строкой и кодировку, чтобы корректно читать .env
# даже когда в пути проекта есть не-ASCII символы.
load_dotenv(dotenv_path=str(ENV_FILE), encoding="utf-8")


class ConfigError(ValueError):
    """Ошибка конфигурации подключения к БД."""


def _get_required_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise ConfigError(f"Не задана обязательная переменная окружения: {name}")
    return value.strip()


def get_db_config(db_name: str | None = None) -> Dict[str, str | int]:
    """Возвращает параметры подключения к PostgreSQL для psycopg2.connect."""
    host = _get_required_env("POSTGRES_HOST")
    port_str = _get_required_env("POSTGRES_PORT")
    user = _get_required_env("POSTGRES_USER")
    password = _get_required_env("POSTGRES_PASSWORD")

    target_db = db_name.strip() if db_name else _get_required_env("POSTGRES_DB")

    try:
        port = int(port_str)
    except ValueError as exc:
        raise ConfigError("POSTGRES_PORT должен быть целым числом.") from exc

    return {
        "host": host,
        "port": port,
        "dbname": target_db,
        "user": user,
        "password": password,
    }


def get_maintenance_db_name() -> str:
    """Служебная БД для операций уровня сервера (например, CREATE DATABASE)."""
    return os.getenv("POSTGRES_MAINTENANCE_DB", "postgres").strip() or "postgres"
