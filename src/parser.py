from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Dict

import psycopg2
from psycopg2.extensions import connection

from db_config import ConfigError, get_db_config
from validate_csv import validate_csv_file


def get_or_create_respondent(cur, name: str, age: int, gender: str, city: str) -> tuple[int, bool]:
    cur.execute(
        """
        SELECT id
        FROM respondents
        WHERE name = %s AND age = %s AND gender = %s AND city = %s
        """,
        (name, age, gender, city),
    )
    row = cur.fetchone()
    if row:
        return row[0], False

    cur.execute(
        """
        INSERT INTO respondents (name, age, gender, city)
        VALUES (%s, %s, %s, %s)
        RETURNING id
        """,
        (name, age, gender, city),
    )
    return cur.fetchone()[0], True


def get_or_create_question(cur, question_text: str) -> tuple[int, bool]:
    cur.execute("SELECT id FROM questions WHERE text = %s", (question_text,))
    row = cur.fetchone()
    if row:
        return row[0], False

    cur.execute(
        """
        INSERT INTO questions (text)
        VALUES (%s)
        RETURNING id
        """,
        (question_text,),
    )
    return cur.fetchone()[0], True


def insert_answer_if_not_exists(cur, respondent_id: int, question_id: int, answer: str) -> bool:
    cur.execute(
        """
        SELECT 1
        FROM answers
        WHERE respondent_id = %s AND question_id = %s AND answer = %s
        """,
        (respondent_id, question_id, answer),
    )
    if cur.fetchone():
        return False

    cur.execute(
        """
        INSERT INTO answers (respondent_id, question_id, answer)
        VALUES (%s, %s, %s)
        """,
        (respondent_id, question_id, answer),
    )
    return True


def process_csv(conn: connection, csv_path: Path) -> Dict[str, int]:
    stats = {
        "processed_rows": 0,
        "added_respondents": 0,
        "added_questions": 0,
        "added_answers": 0,
    }

    with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        with conn.cursor() as cur:
            for row in reader:
                cleaned = {k: (v or "").strip() for k, v in row.items()}

                # Пустые строки пропускаем.
                if all(value == "" for value in cleaned.values()):
                    continue

                name = cleaned["name"]
                age = int(cleaned["age"])
                gender = cleaned["gender"]
                city = cleaned["city"]
                question_text = cleaned["question"]
                answer_text = cleaned["answer"]

                respondent_id, is_new_respondent = get_or_create_respondent(
                    cur, name=name, age=age, gender=gender, city=city
                )
                if is_new_respondent:
                    stats["added_respondents"] += 1

                question_id, is_new_question = get_or_create_question(cur, question_text)
                if is_new_question:
                    stats["added_questions"] += 1

                is_new_answer = insert_answer_if_not_exists(
                    cur, respondent_id=respondent_id, question_id=question_id, answer=answer_text
                )
                if is_new_answer:
                    stats["added_answers"] += 1

                stats["processed_rows"] += 1

    return stats


def main() -> int:
    if len(sys.argv) < 2:
        print("Использование: python src/parser.py data/sample_data.csv")
        return 1

    csv_path = Path(sys.argv[1]).resolve()

    is_valid, errors = validate_csv_file(csv_path)
    if not is_valid:
        print("Ошибка: CSV не прошел валидацию:")
        for error in errors:
            print(f"- {error}")
        return 1

    try:
        config = get_db_config()
        with psycopg2.connect(**config) as conn:
            stats = process_csv(conn, csv_path)
            conn.commit()

        print("Загрузка завершена успешно.")
        print(f"Обработано строк: {stats['processed_rows']}")
        print(f"Добавлено респондентов: {stats['added_respondents']}")
        print(f"Добавлено вопросов: {stats['added_questions']}")
        print(f"Добавлено ответов: {stats['added_answers']}")
        return 0

    except ConfigError as exc:
        print(f"Ошибка конфигурации: {exc}")
        return 1
    except psycopg2.Error as exc:
        print(f"Ошибка PostgreSQL: {exc}")
        return 1
    except Exception as exc:
        print(f"Непредвиденная ошибка: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
