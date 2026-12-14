"""Acceso a datos (SQLite) y datos de demostración."""
import random
import sqlite3

from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'docente'))
);
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT NOT NULL,
    career TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    credits INTEGER NOT NULL CHECK (credits BETWEEN 1 AND 10),
    teacher TEXT NOT NULL,
    period TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    nota1 REAL CHECK (nota1 IS NULL OR (nota1 >= 0 AND nota1 <= 20)),
    nota2 REAL CHECK (nota2 IS NULL OR (nota2 >= 0 AND nota2 <= 20)),
    nota3 REAL CHECK (nota3 IS NULL OR (nota3 >= 0 AND nota3 <= 20)),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (student_id, course_id)
);
"""

CAREERS = [
    "Ingeniería de Software",
    "Administración de Empresas",
    "Diseño Gráfico",
    "Contabilidad",
    "Redes y Comunicaciones",
]

DEMO_STUDENTS = [
    ("20260001", "Lucía", "Ramírez Torres", "Ingeniería de Software"),
    ("20260002", "Mateo", "Quispe Huamán", "Ingeniería de Software"),
    ("20260003", "Valeria", "Flores Castro", "Diseño Gráfico"),
    ("20260004", "Diego", "Salazar Rojas", "Administración de Empresas"),
    ("20260005", "Camila", "Vargas Núñez", "Contabilidad"),
    ("20260006", "Sebastián", "Paredes Díaz", "Redes y Comunicaciones"),
    ("20260007", "Fernanda", "Mendoza Ruiz", "Ingeniería de Software"),
    ("20260008", "Andrés", "Chávez Lara", "Redes y Comunicaciones"),
    ("20260009", "Isabella", "Ortega Peña", "Diseño Gráfico"),
    ("20260010", "Joaquín", "Herrera Soto", "Administración de Empresas"),
    ("20260011", "Renata", "Campos Vega", "Contabilidad"),
    ("20260012", "Gabriel", "Medina Cruz", "Ingeniería de Software"),
]

DEMO_COURSES = [
    ("INF101", "Fundamentos de Programación", 4, "Mg. Carlos Mendoza", "2026-II"),
    ("INF204", "Bases de Datos", 4, "Ing. Rosa Delgado", "2026-II"),
    ("INF210", "Redes de Computadoras", 3, "Mg. Luis Paredes", "2026-II"),
    ("INF305", "Despliegue y Operación (DevOps)", 4, "Ing. Ana Villanueva", "2026-II"),
    ("MAT120", "Matemática Discreta", 3, "Dr. Jorge Lozano", "2026-II"),
    ("ADM150", "Gestión de Proyectos", 3, "Mg. Patricia Salas", "2026-II"),
]


def get_db():
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE"], timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    cfg = current_app.config
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, full_name, role) VALUES (?,?,?,?)",
        ("admin", generate_password_hash(cfg["ADMIN_PASSWORD"]), "Administrador Académico", "admin"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, full_name, role) VALUES (?,?,?,?)",
        ("docente", generate_password_hash(cfg["DOCENTE_PASSWORD"]), "Prof. Carlos Mendoza", "docente"),
    )
    if cfg["SEED_DEMO"]:
        seed_demo(conn)
    conn.commit()


def seed_demo(conn):
    """Carga datos de ejemplo solo si la base está vacía (idempotente)."""
    if conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]:
        return
    for code, first, last, career in DEMO_STUDENTS:
        email = f"{first}.{last.split()[0]}@instituto.edu.pe".lower()
        for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u")):
            email = email.replace(a, b)
        conn.execute(
            "INSERT OR IGNORE INTO students (code, first_name, last_name, email, career) VALUES (?,?,?,?,?)",
            (code, first, last, email, career),
        )
    for code, name, credits, teacher, period in DEMO_COURSES:
        conn.execute(
            "INSERT OR IGNORE INTO courses (code, name, credits, teacher, period) VALUES (?,?,?,?,?)",
            (code, name, credits, teacher, period),
        )
    rng = random.Random(2026)
    student_ids = [r[0] for r in conn.execute("SELECT id FROM students")]
    course_ids = [r[0] for r in conn.execute("SELECT id FROM courses")]
    for sid in student_ids:
        for cid in rng.sample(course_ids, 4):
            notes = [round(rng.uniform(7, 19.5), 1) for _ in range(3)]
            # Algunas matrículas quedan con notas pendientes ("En curso")
            if rng.random() < 0.25:
                notes[2] = None
            if rng.random() < 0.1:
                notes[1] = notes[2] = None
            conn.execute(
                "INSERT OR IGNORE INTO enrollments (student_id, course_id, nota1, nota2, nota3) VALUES (?,?,?,?,?)",
                (sid, cid, *notes),
            )
