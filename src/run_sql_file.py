from __future__ import annotations

import sys
from pathlib import Path

import psycopg2

from db_config import ConfigError, get_db_config, get_maintenance_db_name

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def resolve_sql_path(path_arg: str) -> Path:
    raw_path = Path(path_arg)
    if raw_path.is_absolute():
        return raw_path
    return (PROJECT_ROOT / raw_path).resolve()


def main() -> int:
    if len(sys.argv) < 2:
        print("Использование: python src/run_sql_file.py sql/02_create_tables.sql [db_name]")
        return 1

    sql_path = resolve_sql_path(sys.argv[1])
    if not sql_path.exists():
        print(f"SQL-файл не найден: {sql_path}")
        return 1

    # Можно явно передать имя БД вторым аргументом, иначе берем из .env.
    explicit_db_name = sys.argv[2] if len(sys.argv) >= 3 else None

    try:
        if explicit_db_name:
            config = get_db_config(db_name=explicit_db_name)
        else:
            # Для скрипта создания БД подключаемся к служебной БД.
            if sql_path.name == "01_create_database.sql":
                config = get_db_config(db_name=get_maintenance_db_name())
            else:
                config = get_db_config()

        sql_text = sql_path.read_text(encoding="utf-8")

        with psycopg2.connect(**config) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute(sql_text)

        print(f"SQL-файл успешно выполнен: {sql_path}")
        print(f"Подключение к БД: {config['dbname']}")
        return 0

    except ConfigError as exc:
        print(f"Ошибка конфигурации: {exc}")
        return 1
    except psycopg2.Error as exc:
        print(f"Ошибка PostgreSQL при выполнении {sql_path.name}: {exc}")
        return 1
    except Exception as exc:
        print(f"Непредвиденная ошибка: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
