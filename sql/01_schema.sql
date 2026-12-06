-- 01_schema.sql: создание таблиц онлайн-школы (CREATE TABLE)
-- Тема 3 «Онлайн-школа», уровень 2 «Продвинутый», база данных: online_school
--
-- Схема (9 таблиц):
--   справочники:  cities, categories
--   сущности:     teachers, students, courses, lessons, homework
--   главная:      enrollments  (запись студента на курс — связь «многие ко многим» students <-> courses)
--   факты:        submissions  (сданные домашние задания)
--
-- Справочники вынесены отдельно: город и категория хранятся один раз,
-- в students и courses лежат только ссылки (city_id, category_id) — дублирования нет.

DROP TABLE IF EXISTS submissions, enrollments, homework, lessons, courses,
                     students, teachers, categories, cities CASCADE;

-- ---------- справочники ----------
CREATE TABLE cities (
    city_id SERIAL PRIMARY KEY,
    name    VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE categories (
    category_id SERIAL PRIMARY KEY,
    name        VARCHAR(60) NOT NULL UNIQUE
);

-- ---------- преподаватели и студенты ----------
CREATE TABLE teachers (
    teacher_id       SERIAL PRIMARY KEY,
    full_name        VARCHAR(100) NOT NULL,
    email            VARCHAR(120) NOT NULL UNIQUE,
    experience_years INTEGER NOT NULL CHECK (experience_years >= 0)
);

CREATE TABLE students (
    student_id    SERIAL PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(120) NOT NULL UNIQUE,
    city_id       INTEGER NOT NULL REFERENCES cities(city_id),
    registered_at DATE NOT NULL
);

-- ---------- курсы, уроки, домашние задания ----------
CREATE TABLE courses (
    course_id   SERIAL PRIMARY KEY,
    title       VARCHAR(120) NOT NULL UNIQUE,
    category_id INTEGER NOT NULL REFERENCES categories(category_id),
    teacher_id  INTEGER NOT NULL REFERENCES teachers(teacher_id),
    price       NUMERIC(10, 2) NOT NULL CHECK (price > 0)
);

CREATE TABLE lessons (
    lesson_id     SERIAL PRIMARY KEY,
    course_id     INTEGER NOT NULL REFERENCES courses(course_id),
    lesson_number INTEGER NOT NULL CHECK (lesson_number > 0),
    title         VARCHAR(150) NOT NULL,
    UNIQUE (course_id, lesson_number)          -- в курсе не бывает двух «уроков №3»
);

CREATE TABLE homework (
    homework_id   SERIAL PRIMARY KEY,
    lesson_id     INTEGER NOT NULL UNIQUE REFERENCES lessons(lesson_id),   -- одно задание на урок
    title         VARCHAR(150) NOT NULL,
    deadline_days INTEGER NOT NULL CHECK (deadline_days > 0)               -- дней на сдачу после открытия урока
);

-- ---------- главная таблица: записи на курс ----------
-- status: completed — прошёл курс, dropped — бросил, active — ещё учится.
-- last_lesson_number — последний урок, до которого студент дошёл
-- (для dropped это урок, на котором он бросил курс).
CREATE TABLE enrollments (
    enrollment_id      SERIAL PRIMARY KEY,
    student_id         INTEGER NOT NULL REFERENCES students(student_id),
    course_id          INTEGER NOT NULL REFERENCES courses(course_id),
    enrolled_at        DATE NOT NULL,
    status             VARCHAR(10) NOT NULL CHECK (status IN ('active', 'completed', 'dropped')),
    finished_at        DATE,
    last_lesson_number INTEGER NOT NULL CHECK (last_lesson_number >= 1),
    paid_amount        NUMERIC(10, 2) NOT NULL CHECK (paid_amount > 0),
    UNIQUE (student_id, course_id),            -- студент записывается на курс один раз
    CHECK (finished_at IS NULL OR finished_at >= enrolled_at),
    CHECK ((status = 'active') = (finished_at IS NULL))   -- дата окончания есть только у завершённых записей
);

-- ---------- сданные домашние задания ----------
CREATE TABLE submissions (
    submission_id SERIAL PRIMARY KEY,
    enrollment_id INTEGER NOT NULL REFERENCES enrollments(enrollment_id),
    homework_id   INTEGER NOT NULL REFERENCES homework(homework_id),
    submitted_at  DATE NOT NULL,
    score         INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    UNIQUE (enrollment_id, homework_id)        -- одно решение на задание
);

-- Индексы на внешние ключи ускоряют JOIN
CREATE INDEX idx_students_city      ON students(city_id);
CREATE INDEX idx_courses_category   ON courses(category_id);
CREATE INDEX idx_courses_teacher    ON courses(teacher_id);
CREATE INDEX idx_enrollments_course ON enrollments(course_id);
CREATE INDEX idx_submissions_enr    ON submissions(enrollment_id);
