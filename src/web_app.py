from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import psycopg2
from flask import Flask, flash, redirect, render_template, request, url_for
from psycopg2.extras import RealDictCursor

from db_config import ConfigError, get_db_config

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PARSER_SCRIPT = PROJECT_ROOT / "src" / "parser.py"

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change_me_for_local_dev")
DB_ERRORS = (ConfigError, psycopg2.Error, UnicodeDecodeError)


def fetch_all(query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    config = get_db_config()
    with psycopg2.connect(**config) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            return list(cur.fetchall())


def fetch_one(query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    config = get_db_config()
    with psycopg2.connect(**config) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            row = cur.fetchone()
            return dict(row) if row else None


def resolve_csv_path(path_text: str) -> Path:
    raw = Path(path_text.strip())
    if raw.is_absolute():
        return raw
    return (PROJECT_ROOT / raw).resolve()


@app.route("/")
def index():
    try:
        summary = {
            "respondents": fetch_one("SELECT COUNT(*) AS count FROM respondents")["count"],
            "questions": fetch_one("SELECT COUNT(*) AS count FROM questions")["count"],
            "answers": fetch_one("SELECT COUNT(*) AS count FROM answers")["count"],
        }
        latest_answers = fetch_all(
            """
            SELECT r.name, q.text AS question, a.answer
            FROM answers a
            JOIN respondents r ON r.id = a.respondent_id
            JOIN questions q ON q.id = a.question_id
            ORDER BY a.id DESC
            LIMIT 10
            """
        )
        return render_template("index.html", summary=summary, latest_answers=latest_answers)
    except DB_ERRORS as exc:
        return render_template("index.html", error=str(exc), summary=None, latest_answers=[])


@app.route("/respondents")
def respondents_page():
    city = request.args.get("city", "").strip()
    gender = request.args.get("gender", "").strip()

    try:
        respondents = fetch_all(
            """
            SELECT id, name, age, gender, city
            FROM respondents
            WHERE (%s = '' OR city ILIKE %s)
              AND (%s = '' OR gender = %s)
            ORDER BY id
            """,
            (city, f"%{city}%", gender, gender),
        )
        return render_template("respondents.html", respondents=respondents, city=city, gender=gender)
    except DB_ERRORS as exc:
        return render_template("respondents.html", error=str(exc), respondents=[], city=city, gender=gender)


@app.route("/questions")
def questions_page():
    selected_qid = request.args.get("q_id", "").strip()
    top_answers: list[dict[str, Any]] = []

    try:
        questions = fetch_all(
            """
            SELECT q.id, q.text, COUNT(a.id) AS answers_count
            FROM questions q
            LEFT JOIN answers a ON a.question_id = q.id
            GROUP BY q.id, q.text
            ORDER BY q.id
            """
        )

        if selected_qid.isdigit():
            top_answers = fetch_all(
                """
                SELECT answer, answers_count
                FROM get_top_answers(%s)
                """,
                (int(selected_qid),),
            )

        return render_template(
            "questions.html",
            questions=questions,
            selected_qid=selected_qid,
            top_answers=top_answers,
        )
    except DB_ERRORS as exc:
        return render_template(
            "questions.html",
            error=str(exc),
            questions=[],
            selected_qid=selected_qid,
            top_answers=[],
        )


@app.route("/answers")
def answers_page():
    question_id = request.args.get("question_id", "").strip()
    answer_text = request.args.get("answer", "").strip()

    try:
        questions = fetch_all("SELECT id, text FROM questions ORDER BY id")
        answers = fetch_all(
            """
            SELECT a.id, r.name, q.text AS question, a.answer
            FROM answers a
            JOIN respondents r ON r.id = a.respondent_id
            JOIN questions q ON q.id = a.question_id
            WHERE (%s = '' OR a.question_id = %s::INT)
              AND (%s = '' OR a.answer ILIKE %s)
            ORDER BY a.id DESC
            LIMIT 200
            """,
            (question_id, question_id if question_id else "0", answer_text, f"%{answer_text}%"),
        )
        return render_template(
            "answers.html",
            questions=questions,
            answers=answers,
            question_id=question_id,
            answer_text=answer_text,
        )
    except DB_ERRORS as exc:
        return render_template(
            "answers.html",
            error=str(exc),
            questions=[],
            answers=[],
            question_id=question_id,
            answer_text=answer_text,
        )


@app.route("/analytics")
def analytics_page():
    popular_qid = request.args.get("popular_qid", "").strip()
    filter_qid = request.args.get("filter_qid", "").strip()
    filter_answer = request.args.get("filter_answer", "").strip()

    try:
        city_counts = fetch_all(
            """
            SELECT city, COUNT(*) AS respondents_count
            FROM respondents
            GROUP BY city
            ORDER BY respondents_count DESC, city
            """
        )
        avg_age = fetch_one("SELECT ROUND(AVG(age)::NUMERIC, 2) AS avg_age FROM respondents")
        gender_counts = fetch_all(
            """
            SELECT gender, COUNT(*) AS respondents_count
            FROM respondents
            GROUP BY gender
            ORDER BY gender
            """
        )
        questions = fetch_all("SELECT id, text FROM questions ORDER BY id")

        popular_answer = None
        top_three = []
        if popular_qid.isdigit():
            popular_answer = fetch_one(
                """
                SELECT a.answer, COUNT(*) AS answers_count
                FROM answers a
                WHERE a.question_id = %s
                GROUP BY a.answer
                ORDER BY answers_count DESC, a.answer
                LIMIT 1
                """,
                (int(popular_qid),),
            )
            top_three = fetch_all("SELECT * FROM get_top_answers(%s)", (int(popular_qid),))

        filtered_respondents: list[dict[str, Any]] = []
        if filter_qid.isdigit() and filter_answer:
            filtered_respondents = fetch_all(
                """
                SELECT r.id, r.name, r.age, r.gender, r.city, q.text AS question, a.answer
                FROM answers a
                JOIN respondents r ON r.id = a.respondent_id
                JOIN questions q ON q.id = a.question_id
                WHERE a.question_id = %s
                  AND a.answer = %s
                ORDER BY r.name
                """,
                (int(filter_qid), filter_answer),
            )

        return render_template(
            "analytics.html",
            city_counts=city_counts,
            avg_age=avg_age,
            gender_counts=gender_counts,
            questions=questions,
            popular_qid=popular_qid,
            popular_answer=popular_answer,
            top_three=top_three,
            filter_qid=filter_qid,
            filter_answer=filter_answer,
            filtered_respondents=filtered_respondents,
        )
    except DB_ERRORS as exc:
        return render_template(
            "analytics.html",
            error=str(exc),
            city_counts=[],
            avg_age=None,
            gender_counts=[],
            questions=[],
            popular_qid=popular_qid,
            popular_answer=None,
            top_three=[],
            filter_qid=filter_qid,
            filter_answer=filter_answer,
            filtered_respondents=[],
        )


@app.route("/upload", methods=["GET", "POST"])
def upload_page():
    output = ""
    csv_path_text = "data/sample_data.csv"

    if request.method == "POST":
        csv_path_text = request.form.get("csv_path", "").strip()
        if not csv_path_text:
            flash("Укажите путь к CSV-файлу.")
            return redirect(url_for("upload_page"))

        csv_path = resolve_csv_path(csv_path_text)
        if not csv_path.exists():
            flash(f"Файл не найден: {csv_path}")
            return redirect(url_for("upload_page"))

        cmd = [sys.executable, str(PARSER_SCRIPT), str(csv_path)]
        process = subprocess.run(cmd, capture_output=True, text=True)
        output = (process.stdout or "") + ("\n" + process.stderr if process.stderr else "")

        if process.returncode == 0:
            flash("CSV успешно загружен в базу данных.")
        else:
            flash("Во время загрузки возникла ошибка. Смотрите вывод ниже.")

    return render_template("upload.html", output=output, csv_path_text=csv_path_text)


if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(host="127.0.0.1", port=port, debug=debug)
