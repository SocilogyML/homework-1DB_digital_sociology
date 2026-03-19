# Sociology Survey DB

Учебная система на PostgreSQL + Python для хранения и анализа результатов социологического опроса.

## Что делает система
- Хранит респондентов, вопросы и ответы в PostgreSQL.
- Выполняет аналитические запросы: по городам, полу, среднему возрасту, популярным ответам.
- Загружает данные из CSV (`name,age,gender,city,question,answer`) через Python-скрипт.
- Дает веб-интерфейс (Flask), чтобы смотреть данные и аналитику вручную.

## Как работает (кратко)
1. SQL-скрипты создают БД, таблицы, индексы, `VIEW popular_answers` и функцию `get_top_answers(q_id)`.
2. `parser.py` читает CSV, валидирует строки, находит/создает респондента и вопрос, добавляет ответ.
3. `web_app.py` подключается к БД через `.env` и показывает таблицы, фильтры и аналитику в браузере.

## Быстрый запуск (Windows)
1. Подготовить окружение и зависимости:
```powershell
conda create -y -n sociology_survey_db python=3.11
conda activate sociology_survey_db
pip install -r requirements.txt
```
2. Настроить подключение:
```powershell
Copy-Item .env.example .env
```
Заполнить в `.env`: `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`.

3. Развернуть БД:
```powershell
python src/run_sql_file.py sql/01_create_database.sql
python src/run_sql_file.py sql/02_create_tables.sql
python src/run_sql_file.py sql/03_seed_test_data.sql
python src/run_sql_file.py sql/04_indexes_view_function.sql
```

4. Запустить веб-интерфейс:
```powershell
python src/web_app.py
```
Открыть `http://127.0.0.1:5000`.

## Полезные команды
```powershell
python src/validate_csv.py data/sample_data.csv
python src/parser.py data/sample_data.csv
python src/run_sql_file.py sql/05_analysis_queries.sql
```