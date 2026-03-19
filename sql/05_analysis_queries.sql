-- 1) Количество респондентов по каждому городу.
SELECT city, COUNT(*) AS respondents_count
FROM respondents
GROUP BY city
ORDER BY respondents_count DESC, city;

-- 2) Средний возраст респондентов.
SELECT ROUND(AVG(age)::NUMERIC, 2) AS avg_age
FROM respondents;

-- 3) Самый популярный ответ на конкретный вопрос.
-- Пример: вопрос с id = 2.
SELECT a.answer, COUNT(*) AS answers_count
FROM answers a
WHERE a.question_id = 2
GROUP BY a.answer
ORDER BY answers_count DESC, a.answer
LIMIT 1;

-- 4) Распределение респондентов по полу.
SELECT gender, COUNT(*) AS respondents_count
FROM respondents
GROUP BY gender
ORDER BY gender;

-- 5) Респонденты, которые ответили на конкретный вопрос заданным образом.
-- Пример: вопрос id = 2, ответ = 'Скорее довольна'.
SELECT r.id, r.name, r.age, r.gender, r.city, q.text AS question, a.answer
FROM answers a
JOIN respondents r ON r.id = a.respondent_id
JOIN questions q ON q.id = a.question_id
WHERE a.question_id = 2
  AND a.answer = 'Скорее довольна'
ORDER BY r.name;

-- Дополнительно: использование VIEW popular_answers.
SELECT *
FROM popular_answers
ORDER BY question_id, answers_count DESC, answer;

-- Дополнительно: использование функции get_top_answers.
-- Пример: получить топ-3 по вопросу id = 2.
SELECT * FROM get_top_answers(2);
