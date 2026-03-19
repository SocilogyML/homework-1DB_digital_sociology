-- Индексы для ускорения типовых выборок.

CREATE INDEX IF NOT EXISTS idx_respondents_city ON respondents(city);
CREATE INDEX IF NOT EXISTS idx_respondents_gender ON respondents(gender);
CREATE INDEX IF NOT EXISTS idx_answers_question_id ON answers(question_id);
CREATE INDEX IF NOT EXISTS idx_answers_respondent_id ON answers(respondent_id);
CREATE INDEX IF NOT EXISTS idx_answers_question_answer ON answers(question_id, answer);

-- VIEW для быстрого анализа популярных ответов по вопросам.

CREATE OR REPLACE VIEW popular_answers AS
SELECT
    q.id AS question_id,
    q.text AS question_text,
    a.answer,
    COUNT(*) AS answers_count
FROM answers a
JOIN questions q ON q.id = a.question_id
GROUP BY q.id, q.text, a.answer;

-- Функция: топ-3 популярных ответа на заданный вопрос.

CREATE OR REPLACE FUNCTION get_top_answers(q_id INT)
RETURNS TABLE(answer TEXT, answers_count BIGINT)
LANGUAGE SQL
STABLE
AS $$
    SELECT
        a.answer,
        COUNT(*) AS answers_count
    FROM answers a
    WHERE a.question_id = q_id
    GROUP BY a.answer
    ORDER BY COUNT(*) DESC, a.answer ASC
    LIMIT 3;
$$;
