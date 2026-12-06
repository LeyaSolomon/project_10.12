"""Генератор sql/02_data.sql для проекта «Онлайн-школа».

Зачем скрипт: 600 записей на курс и ~2,5 тыс. сдач домашек вручную не набрать.
Скрипт с фиксированным seed (одинаковый результат при каждом запуске) пишет
обычные INSERT-ы в sql/02_data.sql — их и выполняет PostgreSQL.

В данные заложены закономерности (иначе выводы будут скучными):
  1. Урок 4 — «стена»: на нём бросают курс в 3-4 раза чаще, чем на других.
  2. Дисциплина студента: кто сдаёт домашки в срок, чаще доходит до конца.
  3. Набор сезонный: пики в январе и сентябре, на выходных записываются чаще.
  4. Сложнее курсы по Data Science, у неопытных преподавателей отсев выше.

Запуск:  python tools/generate_data.py
"""
import random
from datetime import date, timedelta
from pathlib import Path

rnd = random.Random(2025)
CUTOFF = date(2025, 12, 1)          # «сегодня» в данных: что позже — ещё не произошло
LESSONS_PER_COURSE = 8
N_STUDENTS, N_ENROLLED_STUDENTS, N_ENROLLMENTS = 280, 250, 600

# ---------- справочники ----------
cities = ["Москва", "Санкт-Петербург", "Казань", "Новосибирск", "Екатеринбург",
          "Нижний Новгород", "Самара", "Краснодар", "Омск", "Ростов-на-Дону"]
city_w = [30, 18, 8, 7, 7, 6, 5, 6, 4, 5]
categories = ["Программирование", "Data Science", "Дизайн", "Маркетинг"]
cat_factor = {1: 1.0, 2: 1.25, 3: 0.85, 4: 0.95}     # множитель риска бросить курс

teachers = [  # id: (ФИО, email, стаж, лат. имя)
    (1, "Анна Волкова", "anna.volkova@school.example", 3),
    (2, "Игорь Смирнов", "igor.smirnov@school.example", 8),
    (3, "Мария Кузнецова", "maria.kuznetsova@school.example", 12),
    (4, "Дмитрий Орлов", "dmitry.orlov@school.example", 5),
    (5, "Елена Попова", "elena.popova@school.example", 10),
    (6, "Сергей Лебедев", "sergey.lebedev@school.example", 6),
]
teacher_exp = {t[0]: t[3] for t in teachers}

courses = [  # id, название, category_id, teacher_id, цена, вес популярности
    (1, "Python с нуля", 1, 2, 18000, 3.0),
    (2, "Основы SQL", 1, 2, 12000, 2.2),
    (3, "HTML и CSS", 1, 1, 15000, 1.4),
    (4, "Анализ данных в pandas", 2, 4, 24000, 2.0),
    (5, "Машинное обучение", 2, 4, 32000, 1.2),
    (6, "Статистика для аналитиков", 2, 5, 22000, 0.9),
    (7, "UX/UI-дизайн", 3, 3, 26000, 1.5),
    (8, "Графический дизайн", 3, 3, 20000, 1.0),
    (9, "Figma для начинающих", 3, 1, 9000, 1.3),
    (10, "SMM-продвижение", 4, 6, 14000, 1.5),
    (11, "Контекстная реклама", 4, 5, 16000, 0.9),
    (12, "Интернет-маркетинг", 4, 6, 19000, 1.0),
]
lesson_titles = {
    1: ["Установка и первая программа", "Переменные и типы данных", "Условия", "Циклы и функции", "Списки и словари", "Работа с файлами", "Модули и библиотеки", "Итоговый проект"],
    2: ["Реляционные базы данных", "SELECT и фильтрация", "Агрегаты и GROUP BY", "JOIN: объединение таблиц", "Подзапросы", "Создание таблиц", "Ограничения и ключи", "Итоговый проект"],
    3: ["Структура HTML-страницы", "Теги и семантика", "Основы CSS", "Блочная модель", "Flexbox", "Адаптивная вёрстка", "Формы", "Итоговый проект"],
    4: ["Знакомство с pandas", "Series и DataFrame", "Фильтрация данных", "Группировка и агрегаты", "Слияние таблиц", "Работа с датами", "Визуализация", "Итоговый проект"],
    5: ["Что такое ML", "Подготовка данных", "Линейная регрессия", "Классификация", "Деревья решений", "Метрики качества", "Кросс-валидация", "Итоговый проект"],
    6: ["Описательная статистика", "Вероятность", "Распределения", "Выборка и оценки", "Проверка гипотез", "A/B-тесты", "Корреляция и регрессия", "Итоговый проект"],
    7: ["Основы UX", "Исследование пользователей", "Сценарии и user flow", "Прототипирование", "Композиция и сетка", "Типографика и цвет", "Юзабилити-тестирование", "Итоговый проект"],
    8: ["История дизайна", "Композиция", "Цвет", "Шрифты", "Векторная графика", "Растровая графика", "Айдентика", "Итоговый проект"],
    9: ["Интерфейс Figma", "Фреймы и сетки", "Текст и цвет", "Компоненты", "Автолейаут", "Прототипы", "Дизайн-система", "Итоговый проект"],
    10: ["Обзор соцсетей", "Целевая аудитория", "Контент-план", "Визуальный стиль", "Продвижение и таргет", "Работа с блогерами", "Аналитика SMM", "Итоговый проект"],
    11: ["Как устроена контекстная реклама", "Семантика и ключевые слова", "Первая кампания", "Тексты объявлений", "Ставки и бюджет", "Ретаргетинг", "Аналитика и цели", "Итоговый проект"],
    12: ["Воронка продаж", "Позиционирование", "SEO-основы", "Email-маркетинг", "Контент-маркетинг", "Метрики CAC и LTV", "Веб-аналитика", "Итоговый проект"],
}

# ---------- студенты ----------
male_first = [("Александр", "aleksandr"), ("Дмитрий", "dmitry"), ("Максим", "maksim"), ("Иван", "ivan"),
              ("Артём", "artem"), ("Никита", "nikita"), ("Михаил", "mikhail"), ("Андрей", "andrey"),
              ("Егор", "egor"), ("Павел", "pavel"), ("Кирилл", "kirill"), ("Илья", "ilya")]
female_first = [("Анна", "anna"), ("Мария", "maria"), ("Елена", "elena"), ("Ольга", "olga"),
                ("Наталья", "natalia"), ("Екатерина", "ekaterina"), ("Дарья", "daria"), ("Алиса", "alisa"),
                ("Полина", "polina"), ("Виктория", "viktoria"), ("Ксения", "ksenia"), ("София", "sofia")]
surnames = [("Иванов", "Иванова", "ivanov"), ("Смирнов", "Смирнова", "smirnov"), ("Кузнецов", "Кузнецова", "kuznetsov"),
            ("Попов", "Попова", "popov"), ("Соколов", "Соколова", "sokolov"), ("Козлов", "Козлова", "kozlov"),
            ("Новиков", "Новикова", "novikov"), ("Морозов", "Морозова", "morozov"), ("Петров", "Петрова", "petrov"),
            ("Волков", "Волкова", "volkov"), ("Васильев", "Васильева", "vasiliev"), ("Зайцев", "Зайцева", "zaitsev"),
            ("Павлов", "Павлова", "pavlov"), ("Семёнов", "Семёнова", "semenov"), ("Голубев", "Голубева", "golubev"),
            ("Богданов", "Богданова", "bogdanov"), ("Воробьёв", "Воробьёва", "vorobev"), ("Фёдоров", "Фёдорова", "fedorov")]

students = {}   # id -> dict
for sid in range(1, N_STUDENTS + 1):
    female = rnd.random() < 0.55
    first = rnd.choice(female_first if female else male_first)
    sn = rnd.choice(surnames)
    r = rnd.random()
    # дисциплина студента — скрытая переменная: вероятность сдать в срок и риск бросить
    kind = "high" if r < 0.55 else "mid" if r < 0.85 else "low"
    students[sid] = dict(
        name=f"{first[0]} {sn[1] if female else sn[0]}",
        email=f"{first[1]}.{sn[2]}{sid}@example.com",
        city=rnd.choices(range(1, 11), weights=city_w)[0],
        kind=kind)
P_ONTIME = {"high": 0.92, "mid": 0.62, "low": 0.28}
P_SUBMIT = {"high": 0.97, "mid": 0.90, "low": 0.68}
RISK = {"high": 0.65, "mid": 1.0, "low": 1.9}
enrolled_pool = rnd.sample(range(1, N_STUDENTS + 1), N_ENROLLED_STUDENTS)

# ---------- записи на курс ----------
month_w = {1: 1.7, 2: 1.1, 3: 0.9, 4: 0.8, 5: 0.7, 6: 0.6, 7: 0.6, 8: 0.9, 9: 1.8, 10: 1.4, 11: 0.9}
days = [date(2025, 1, 1) + timedelta(d) for d in range((date(2025, 11, 15) - date(2025, 1, 1)).days + 1)]

def day_weight(d, category_id):
    w = month_w[d.month] * (1.4 if d.weekday() >= 5 else 1.0)
    if category_id == 1 and d.month in (1, 9):          # программирование растёт в пиковые месяцы
        w *= 1.5
    return w

pairs, seen = [], set()
course_w = [c[5] for c in courses]
while len(pairs) < N_ENROLLMENTS:
    s = rnd.choice(enrolled_pool)
    c = rnd.choices(courses, weights=course_w)[0]
    if (s, c[0]) in seen:
        continue
    seen.add((s, c[0]))
    d = rnd.choices(days, weights=[day_weight(x, c[2]) for x in days])[0]
    pairs.append((s, c, d))
pairs.sort(key=lambda p: (p[2], p[0]))

HAZARD = {1: 0.03, 2: 0.05, 3: 0.06, 4: 0.20, 5: 0.07, 6: 0.05, 7: 0.04}   # шанс бросить после урока k

def opens(enr_date, k):          # урок k открывается раз в неделю
    return enr_date + timedelta(days=7 * (k - 1))

enrollments, submissions, homework = [], [], []
hw_deadline = {}
lesson_id = 0
lessons = []
for c in courses:
    for n in range(1, LESSONS_PER_COURSE + 1):
        lesson_id += 1
        lessons.append((lesson_id, c[0], n, lesson_titles[c[0]][n - 1]))
        hw_deadline[(c[0], n)] = rnd.choice([5, 7, 7, 7, 10])
        homework.append((lesson_id, lesson_id, f"Практика: {lesson_titles[c[0]][n - 1]}", hw_deadline[(c[0], n)]))
hw_id = {(l[1], l[2]): l[0] for l in lessons}

def pick_day(lo, hi):
    ds = [lo + timedelta(i) for i in range((hi - lo).days + 1)]
    return rnd.choices(ds, weights=[2.2 if d.weekday() >= 5 else 1.0 for d in ds])[0]

sub_id = 0
for eid, (sid, c, d0) in enumerate(pairs, start=1):
    cid, _, cat, tid, price, _ = c
    st = students[sid]
    mult = cat_factor[cat] * (1.3 - 0.04 * teacher_exp[tid]) * RISK[st["kind"]]
    last, status = LESSONS_PER_COURSE, "completed"
    for k in range(1, LESSONS_PER_COURSE):
        if rnd.random() < min(0.9, HAZARD[k] * mult):
            last, status = k, "dropped"
            break
    finish = opens(d0, last) + timedelta(days=rnd.randint(2, 7))
    if finish > CUTOFF:                                   # ещё учится
        status, finish = "active", None
        last = max(k for k in range(1, last + 1) if opens(d0, k) <= CUTOFF)
    discount = rnd.choice([0, 0, 0, 0.10, 0.15, 0.20])
    paid = round(price * (1 - discount))
    enrollments.append((eid, sid, cid, d0, status, finish, last, paid))
    for k in range(1, last + 1):
        p_sub = P_SUBMIT[st["kind"]] * (0.5 if (status == "dropped" and k == last) else 1.0)
        if rnd.random() > p_sub:
            continue
        o = opens(d0, k)
        dl = hw_deadline[(cid, k)]
        on_time = rnd.random() < P_ONTIME[st["kind"]]
        sd = pick_day(o, o + timedelta(days=dl)) if on_time else pick_day(o + timedelta(days=dl + 1), o + timedelta(days=dl + 10))
        if sd > CUTOFF:
            continue
        score = rnd.gauss(80 if on_time else 66, 10 if on_time else 13) - (6 if k == 4 else 0) - (3 if cat == 2 else 0)
        score = int(max(30, min(100, round(score))))
        sub_id += 1
        submissions.append((sub_id, eid, hw_id[(cid, k)], sd, score))

# ---------- даты регистрации студентов ----------
first_enr = {}
for e in enrollments:
    first_enr[e[1]] = min(first_enr.get(e[1], e[3]), e[3])
for sid, s in students.items():
    if sid in first_enr:
        s["reg"] = first_enr[sid] - timedelta(days=rnd.randint(0, 30))
    else:
        s["reg"] = date(2025, 1, 1) + timedelta(days=rnd.randint(0, 330))

# ---------- запись SQL ----------
def q(v):
    if v is None:
        return "NULL"
    if isinstance(v, date):
        return f"'{v.isoformat()}'"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return str(v)

def block(table, cols, rows, chunk=100):
    out = []
    for i in range(0, len(rows), chunk):
        part = rows[i:i + chunk]
        vals = ",\n".join("  (" + ", ".join(q(v) for v in r) + ")" for r in part)
        out.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES\n{vals};\n")
    return "\n".join(out)

parts = ["-- 02_data.sql: заполнение таблиц данными (INSERT)\n"
         "-- Файл сгенерирован скриптом tools/generate_data.py (seed фиксирован — результат воспроизводим).\n"
         "-- Выполнять после 01_schema.sql. Порядок вставки учитывает внешние ключи.\n"]
parts.append("-- Справочники\n" + block("cities", ["city_id", "name"], list(enumerate(cities, 1))))
parts.append(block("categories", ["category_id", "name"], list(enumerate(categories, 1))))
parts.append("-- Преподаватели и курсы\n" + block("teachers", ["teacher_id", "full_name", "email", "experience_years"], teachers))
parts.append(block("courses", ["course_id", "title", "category_id", "teacher_id", "price"], [c[:5] for c in courses]))
parts.append("-- Уроки (по 8 на курс) и домашние задания (по одному на урок)\n" +
             block("lessons", ["lesson_id", "course_id", "lesson_number", "title"], lessons))
parts.append(block("homework", ["homework_id", "lesson_id", "title", "deadline_days"], homework))
parts.append("-- Студенты\n" + block("students", ["student_id", "full_name", "email", "city_id", "registered_at"],
             [(i, s["name"], s["email"], s["city"], s["reg"]) for i, s in students.items()]))
parts.append("-- Записи на курс (главная таблица, 600 строк)\n" + block(
    "enrollments", ["enrollment_id", "student_id", "course_id", "enrolled_at", "status", "finished_at", "last_lesson_number", "paid_amount"], enrollments))
parts.append("-- Сданные домашние задания\n" + block("submissions", ["submission_id", "enrollment_id", "homework_id", "submitted_at", "score"], submissions))
seqs = [("cities", "city_id"), ("categories", "category_id"), ("teachers", "teacher_id"), ("courses", "course_id"),
        ("lessons", "lesson_id"), ("homework", "homework_id"), ("students", "student_id"),
        ("enrollments", "enrollment_id"), ("submissions", "submission_id")]
parts.append("-- Сдвигаем счётчики SERIAL, чтобы следующие INSERT без id не конфликтовали\n" +
             "\n".join(f"SELECT setval(pg_get_serial_sequence('{t}', '{c}'), (SELECT MAX({c}) FROM {t}));" for t, c in seqs) + "\n")

out = Path(__file__).resolve().parent.parent / "sql" / "02_data.sql"
out.write_text("\n".join(parts), encoding="utf-8")
print(f"записано {out}: enrollments={len(enrollments)}, submissions={len(submissions)}, students={len(students)}")
