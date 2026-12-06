"""Строит er_diagram.png по реальной схеме базы (information_schema) через Graphviz.

Запасной вариант: основной способ по заданию — DBeaver (правой кнопкой по схеме public → View Diagram →
экспорт картинкой). Если у вас DBeaver, сохраните диаграмму из него поверх этого файла.
Запуск:  python tools/make_er_diagram.py   (нужны psycopg2 и установленный Graphviz: команда dot)
"""
import os, subprocess
from pathlib import Path
import psycopg2

conn = psycopg2.connect(host="localhost", port=5432, dbname="online_school",
                        user="postgres", password=os.getenv("PGPASSWORD", "1234"))
cur = conn.cursor()
cur.execute("""SELECT table_name, column_name, data_type, is_nullable
               FROM information_schema.columns WHERE table_schema='public'
               ORDER BY table_name, ordinal_position""")
cols = {}
for t, c, d, n in cur.fetchall():
    cols.setdefault(t, []).append((c, d, n))
cur.execute("""SELECT tc.table_name, kcu.column_name, tc.constraint_type
               FROM information_schema.table_constraints tc
               JOIN information_schema.key_column_usage kcu USING (constraint_name, table_schema)
               WHERE tc.table_schema='public' AND tc.constraint_type IN ('PRIMARY KEY','UNIQUE')""")
pk, uq = set(), set()
for t, c, k in cur.fetchall():
    (pk if k == "PRIMARY KEY" else uq).add((t, c))
cur.execute("""SELECT tc.table_name, kcu.column_name, ccu.table_name
               FROM information_schema.table_constraints tc
               JOIN information_schema.key_column_usage kcu USING (constraint_name, table_schema)
               JOIN information_schema.constraint_column_usage ccu USING (constraint_name, table_schema)
               WHERE tc.constraint_type='FOREIGN KEY' AND tc.table_schema='public'""")
fks = cur.fetchall()
fk_cols = {(t, c) for t, c, _ in fks}

SHORT = {"integer": "int4", "character varying": "varchar", "numeric": "numeric", "date": "date"}
HEAD = {"enrollments": "#f4b183", "submissions": "#ffe699", "cities": "#c5e0b4", "categories": "#c5e0b4"}
lines = ['digraph ER {', 'rankdir=LR; nodesep=0.5; ranksep=1.2; bgcolor="white";',
         'node [shape=plain, fontname="Helvetica"]; edge [color="#44546a", arrowhead=crow, arrowtail=tee, dir=both, penwidth=1.3];',
         'labelloc=t; fontsize=20; fontname="Helvetica-Bold"; label="ER-диаграмма: онлайн-школа (online_school)";']
for t, cs in cols.items():
    rows = []
    for c, d, n in cs:
        mark = "PK" if (t, c) in pk else "FK" if (t, c) in fk_cols else "UQ" if (t, c) in uq else ""
        nn = "" if n == "YES" else " NOT NULL"
        bold = "<B>%s</B>" % c if mark == "PK" else c
        rows.append(f'<TR><TD ALIGN="LEFT" PORT="{c}">{mark}</TD><TD ALIGN="LEFT">{bold}</TD>'
                    f'<TD ALIGN="LEFT"><FONT COLOR="#595959">{SHORT.get(d, d)}{nn}</FONT></TD></TR>')
    lines.append(f'{t} [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" COLOR="#44546a">'
                 f'<TR><TD COLSPAN="3" BGCOLOR="{HEAD.get(t, "#bdd7ee")}"><B>{t}</B></TD></TR>{"".join(rows)}</TABLE>>];')
for t, c, ref in fks:
    lines.append(f'{ref} -> {t}:"{c}" [arrowhead=crow, arrowtail=tee];')
lines.append("}")
out = Path(__file__).resolve().parent.parent / "er_diagram.png"
subprocess.run(["dot", "-Tpng", "-Gdpi=170", "-o", str(out)], input="\n".join(lines).encode(), check=True)
print("записано", out)
