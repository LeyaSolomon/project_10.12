-- 03_queries.sql: аналитические запросы к базе online_school
-- У каждого запроса в комментарии указано, на какой вопрос он отвечает.
-- «Срез данных» — 1 декабря 2025: записи со статусом active ещё не закончены,
-- поэтому в долях завершения учитываются только completed и dropped.


-- Q1. [WHERE + ORDER BY] Какие дорогие записи (оплачено от 20 000 ₽) закончились отчислением?
--     Сначала самые крупные суммы.
SELECT enrollment_id, student_id, course_id, enrolled_at, last_lesson_number, paid_amount
FROM enrollments
WHERE status = 'dropped'
  AND paid_amount >= 20000
ORDER BY paid_amount DESC, enrolled_at
LIMIT 15;


-- Q2. [COUNT / SUM / AVG + GROUP BY] Сколько записей, выручки и какой средний платёж
--     в каждом статусе (active / completed / dropped)?
SELECT status,
       COUNT(*)                      AS enrollments,
       SUM(paid_amount)              AS revenue,
       ROUND(AVG(paid_amount), 0)    AS avg_payment
FROM enrollments
GROUP BY status
ORDER BY enrollments DESC;


-- Q3. [JOIN двух таблиц] Какой преподаватель ведёт какие курсы и сколько они стоят?
SELECT t.full_name AS teacher, t.experience_years, c.title AS course, c.price
FROM courses c
JOIN teachers t ON t.teacher_id = c.teacher_id
ORDER BY t.full_name, c.price DESC;


-- Q4. [топ-N: ORDER BY + LIMIT] Какие 5 курсов принесли больше всего выручки?
SELECT c.title, COUNT(*) AS enrollments, SUM(e.paid_amount) AS revenue
FROM enrollments e
JOIN courses c ON c.course_id = e.course_id
GROUP BY c.title
ORDER BY revenue DESC
LIMIT 5;


-- Q5. [JOIN трёх таблиц] Какая доля студентов завершает курс у каждого преподавателя и в каждой категории?
--     Берём только закончившиеся записи (без active), иначе доля занизится из-за тех, кто ещё учится.
SELECT cat.name AS category,
       t.full_name AS teacher,
       t.experience_years,
       COUNT(*) AS finished_enrollments,
       ROUND(100.0 * COUNT(*) FILTER (WHERE e.status = 'completed') / COUNT(*), 1) AS completion_pct
FROM enrollments e
JOIN courses c    ON c.course_id = e.course_id
JOIN teachers t   ON t.teacher_id = c.teacher_id
JOIN categories cat ON cat.category_id = c.category_id
WHERE e.status <> 'active'
GROUP BY cat.name, t.full_name, t.experience_years
ORDER BY completion_pct DESC;


-- Q6. [LEFT JOIN: записи без связей] Какие студенты зарегистрировались, но ни разу не записались на курс?
--     Из какого города их больше всего? (кандидаты для рассылки с акцией)
SELECT ci.name AS city, COUNT(*) AS students_without_courses
FROM students s
LEFT JOIN enrollments e ON e.student_id = s.student_id
JOIN cities ci ON ci.city_id = s.city_id
WHERE e.enrollment_id IS NULL
GROUP BY ci.name
ORDER BY students_without_courses DESC, ci.name;


-- Q7. [GROUP BY + HAVING] На каком уроке чаще всего бросают курс?
--     Группируем отчисленных по уроку, на котором они остановились;
--     HAVING оставляет только уроки, где бросили не меньше 10 раз.
SELECT l.lesson_number,
       COUNT(*) AS dropped_students,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_of_dropouts_pct
FROM enrollments e
JOIN lessons l ON l.course_id = e.course_id
              AND l.lesson_number = e.last_lesson_number
WHERE e.status = 'dropped'
GROUP BY l.lesson_number
HAVING COUNT(*) >= 10
ORDER BY dropped_students DESC;


-- Q8. [подзапрос] Какие записи оплачены дороже, чем в среднем по своему курсу?
--     Коррелированный подзапрос считает среднюю оплату курса для каждой строки.
SELECT e.enrollment_id, c.title, e.paid_amount,
       (SELECT ROUND(AVG(e2.paid_amount), 0)
        FROM enrollments e2
        WHERE e2.course_id = e.course_id) AS course_avg_payment
FROM enrollments e
JOIN courses c ON c.course_id = e.course_id
WHERE e.paid_amount > (SELECT AVG(e2.paid_amount)
                       FROM enrollments e2
                       WHERE e2.course_id = e.course_id)
ORDER BY e.paid_amount DESC
LIMIT 10;


-- Q9. [JOIN четырёх таблиц + HAVING] Связана ли сдача домашек в срок с окончанием курса?
--     Срок сдачи = дата записи + 7 дней на каждый предыдущий урок + deadline_days задания.
--     Для каждого статуса считаем долю работ, сданных в срок, и средний балл.
SELECT e.status,
       COUNT(*) AS submissions,
       ROUND(100.0 * COUNT(*) FILTER (
           WHERE s.submitted_at <= e.enrolled_at + 7 * (l.lesson_number - 1) + h.deadline_days
       ) / COUNT(*), 1) AS on_time_pct,
       ROUND(AVG(s.score), 1) AS avg_score
FROM submissions s
JOIN enrollments e ON e.enrollment_id = s.enrollment_id
JOIN homework h    ON h.homework_id = s.homework_id
JOIN lessons l     ON l.lesson_id = h.lesson_id
WHERE e.status <> 'active'
GROUP BY e.status
HAVING COUNT(*) >= 100;
