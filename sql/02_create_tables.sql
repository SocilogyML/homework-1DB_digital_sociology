-- Создание таблиц для хранения результатов социологического опроса.

CREATE TABLE IF NOT EXISTS respondents (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    age INTEGER NOT NULL CHECK (age > 0),
    gender TEXT NOT NULL CHECK (gender IN ('М', 'Ж')),
    city TEXT NOT NULL,
    UNIQUE (name, age, gender, city)
);

CREATE TABLE IF NOT EXISTS questions (
    id SERIAL PRIMARY KEY,
    text TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS answers (
    id SERIAL PRIMARY KEY,
    respondent_id INTEGER NOT NULL REFERENCES respondents(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    answer TEXT NOT NULL,
    UNIQUE (respondent_id, question_id, answer)
);
