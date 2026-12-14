"""Rutas HTTP del sistema académico."""
import functools
import re
import sqlite3
import time

from flask import (
    Blueprint, current_app, flash, g, jsonify, redirect, render_template,
    request, session, url_for, abort,
)
from werkzeug.security import check_password_hash

from . import START_TIME
from .db import CAREERS, get_db
from .services import dashboard_stats, enrich, parse_grade

bp = Blueprint("main", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------------------------------------------------------------- seguridad
@bp.before_app_request
def load_user():
    uid = session.get("user_id")
    g.user = None
    if uid is not None:
        g.user = get_db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("main.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @functools.wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


# ----------------------------------------------------------- autenticación
@bp.route("/login", methods=("GET", "POST"))
def login():
    if g.user is not None:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            nxt = request.args.get("next", "")
            if not nxt.startswith("/") or nxt.startswith("//"):
                nxt = url_for("main.dashboard")
            return redirect(nxt)
        flash("Usuario o contraseña incorrectos.", "error")
    return render_template("login.html")


@bp.route("/logout", methods=("POST",))
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "success")
    return redirect(url_for("main.login"))


# ------------------------------------------------------------ operación
@bp.route("/health")
def health():
    try:
        get_db().execute("SELECT 1").fetchone()
        database = "ok"
    except sqlite3.Error:
        database = "error"
    code = 200 if database == "ok" else 503
    return (
        jsonify(
            status="ok" if code == 200 else "degraded",
            database=database,
            version=current_app.config["APP_VERSION"],
            environment=current_app.config["APP_ENV"],
            uptime_seconds=int(time.time() - START_TIME),
        ),
        code,
    )


@bp.route("/version")
def version():
    return jsonify(version=current_app.config["APP_VERSION"])


@bp.route("/api/stats")
@login_required
def api_stats():
    return jsonify(dashboard_stats(get_db()))


# ------------------------------------------------------------- dashboard
@bp.route("/")
@login_required
def dashboard():
    conn = get_db()
    stats = dashboard_stats(conn)
    recent = conn.execute("SELECT * FROM students ORDER BY id DESC LIMIT 5").fetchall()
    return render_template("dashboard.html", stats=stats, recent=recent)


# ------------------------------------------------------------ estudiantes
def _student_form():
    data = {k: request.form.get(k, "").strip() for k in ("code", "first_name", "last_name", "email", "career")}
    errors = []
    if not data["code"]:
        errors.append("El código es obligatorio.")
    if not data["first_name"] or not data["last_name"]:
        errors.append("Nombres y apellidos son obligatorios.")
    if not EMAIL_RE.match(data["email"]):
        errors.append("El correo electrónico no es válido.")
    if data["career"] not in CAREERS:
        errors.append("Selecciona una carrera válida.")
    return data, errors


@bp.route("/students")
@login_required
def students():
    q = request.args.get("q", "").strip()
    like = f"%{q}%"
    rows = get_db().execute(
        """SELECT s.*, (SELECT COUNT(*) FROM enrollments e WHERE e.student_id = s.id) AS n_courses
           FROM students s
           WHERE ? = '' OR s.code LIKE ? OR s.first_name LIKE ? OR s.last_name LIKE ? OR s.career LIKE ?
           ORDER BY s.last_name, s.first_name""",
        (q, like, like, like, like),
    ).fetchall()
    return render_template("students.html", students=rows, q=q, careers=CAREERS)


@bp.route("/students/new", methods=("POST",))
@admin_required
def student_new():
    data, errors = _student_form()
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.students"))
    try:
        get_db().execute(
            "INSERT INTO students (code, first_name, last_name, email, career) VALUES (?,?,?,?,?)",
            (data["code"], data["first_name"], data["last_name"], data["email"], data["career"]),
        )
        get_db().commit()
        flash("Estudiante registrado correctamente.", "success")
    except sqlite3.IntegrityError:
        flash("Ya existe un estudiante con ese código.", "error")
    return redirect(url_for("main.students"))


@bp.route("/students/<int:sid>/edit", methods=("POST",))
@admin_required
def student_edit(sid):
    conn = get_db()
    if not conn.execute("SELECT 1 FROM students WHERE id = ?", (sid,)).fetchone():
        abort(404)
    data, errors = _student_form()
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.students"))
    try:
        conn.execute(
            "UPDATE students SET code=?, first_name=?, last_name=?, email=?, career=? WHERE id=?",
            (data["code"], data["first_name"], data["last_name"], data["email"], data["career"], sid),
        )
        conn.commit()
        flash("Datos del estudiante actualizados.", "success")
    except sqlite3.IntegrityError:
        flash("Ya existe un estudiante con ese código.", "error")
    return redirect(url_for("main.students"))


@bp.route("/students/<int:sid>/delete", methods=("POST",))
@admin_required
def student_delete(sid):
    conn = get_db()
    conn.execute("DELETE FROM students WHERE id = ?", (sid,))
    conn.commit()
    flash("Estudiante eliminado.", "success")
    return redirect(url_for("main.students"))


@bp.route("/students/<int:sid>")
@login_required
def student_detail(sid):
    conn = get_db()
    student = conn.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone()
    if student is None:
        abort(404)
    rows = [
        enrich(r)
        for r in conn.execute(
            """SELECT e.*, c.code AS course_code, c.name AS course_name, c.credits, c.teacher
               FROM enrollments e JOIN courses c ON c.id = e.course_id
               WHERE e.student_id = ? ORDER BY c.code""",
            (sid,),
        )
    ]
    avgs = [r["promedio"] for r in rows if r["promedio"] is not None]
    overall = round(sum(avgs) / len(avgs), 1) if avgs else None
    credits = sum(r["credits"] for r in rows if r["estado"] == "Aprobado")
    return render_template("student_detail.html", student=student, rows=rows, overall=overall, credits=credits)


# ---------------------------------------------------------------- cursos
def _course_form():
    data = {k: request.form.get(k, "").strip() for k in ("code", "name", "credits", "teacher", "period")}
    errors = []
    if not data["code"] or not data["name"] or not data["teacher"] or not data["period"]:
        errors.append("Código, nombre, docente y periodo son obligatorios.")
    try:
        data["credits"] = int(data["credits"])
        if not 1 <= data["credits"] <= 10:
            raise ValueError
    except ValueError:
        errors.append("Los créditos deben ser un número entre 1 y 10.")
    return data, errors


@bp.route("/courses")
@login_required
def courses():
    rows = get_db().execute(
        """SELECT c.*, (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id) AS n_students
           FROM courses c ORDER BY c.code"""
    ).fetchall()
    return render_template("courses.html", courses=rows)


@bp.route("/courses/new", methods=("POST",))
@admin_required
def course_new():
    data, errors = _course_form()
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.courses"))
    try:
        get_db().execute(
            "INSERT INTO courses (code, name, credits, teacher, period) VALUES (?,?,?,?,?)",
            (data["code"], data["name"], data["credits"], data["teacher"], data["period"]),
        )
        get_db().commit()
        flash("Curso creado correctamente.", "success")
    except sqlite3.IntegrityError:
        flash("Ya existe un curso con ese código.", "error")
    return redirect(url_for("main.courses"))


@bp.route("/courses/<int:cid>/edit", methods=("POST",))
@admin_required
def course_edit(cid):
    conn = get_db()
    if not conn.execute("SELECT 1 FROM courses WHERE id = ?", (cid,)).fetchone():
        abort(404)
    data, errors = _course_form()
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.courses"))
    try:
        conn.execute(
            "UPDATE courses SET code=?, name=?, credits=?, teacher=?, period=? WHERE id=?",
            (data["code"], data["name"], data["credits"], data["teacher"], data["period"], cid),
        )
        conn.commit()
        flash("Curso actualizado.", "success")
    except sqlite3.IntegrityError:
        flash("Ya existe un curso con ese código.", "error")
    return redirect(url_for("main.courses"))


@bp.route("/courses/<int:cid>/delete", methods=("POST",))
@admin_required
def course_delete(cid):
    conn = get_db()
    conn.execute("DELETE FROM courses WHERE id = ?", (cid,))
    conn.commit()
    flash("Curso eliminado.", "success")
    return redirect(url_for("main.courses"))


@bp.route("/courses/<int:cid>")
@login_required
def course_detail(cid):
    conn = get_db()
    course = conn.execute("SELECT * FROM courses WHERE id = ?", (cid,)).fetchone()
    if course is None:
        abort(404)
    rows = [
        enrich(r)
        for r in conn.execute(
            """SELECT e.*, s.code AS student_code, s.first_name, s.last_name, s.career
               FROM enrollments e JOIN students s ON s.id = e.student_id
               WHERE e.course_id = ? ORDER BY s.last_name, s.first_name""",
            (cid,),
        )
    ]
    available = conn.execute(
        """SELECT id, code, first_name, last_name FROM students
           WHERE id NOT IN (SELECT student_id FROM enrollments WHERE course_id = ?)
           ORDER BY last_name, first_name""",
        (cid,),
    ).fetchall()
    avgs = [r["promedio"] for r in rows if r["promedio"] is not None]
    course_avg = round(sum(avgs) / len(avgs), 1) if avgs else None
    return render_template("course_detail.html", course=course, rows=rows, available=available, course_avg=course_avg)


@bp.route("/courses/<int:cid>/enroll", methods=("POST",))
@admin_required
def enroll(cid):
    conn = get_db()
    try:
        sid = int(request.form.get("student_id", ""))
    except ValueError:
        flash("Selecciona un estudiante.", "error")
        return redirect(url_for("main.course_detail", cid=cid))
    if not conn.execute("SELECT 1 FROM courses WHERE id = ?", (cid,)).fetchone():
        abort(404)
    try:
        conn.execute("INSERT INTO enrollments (student_id, course_id) VALUES (?,?)", (sid, cid))
        conn.commit()
        flash("Estudiante matriculado en el curso.", "success")
    except sqlite3.IntegrityError:
        flash("No se pudo matricular (estudiante inexistente o ya matriculado).", "error")
    return redirect(url_for("main.course_detail", cid=cid))


@bp.route("/enrollments/<int:eid>/delete", methods=("POST",))
@admin_required
def enrollment_delete(eid):
    conn = get_db()
    row = conn.execute("SELECT course_id FROM enrollments WHERE id = ?", (eid,)).fetchone()
    if row is None:
        abort(404)
    conn.execute("DELETE FROM enrollments WHERE id = ?", (eid,))
    conn.commit()
    flash("Matrícula anulada.", "success")
    return redirect(url_for("main.course_detail", cid=row["course_id"]))


@bp.route("/enrollments/<int:eid>/grades", methods=("POST",))
@login_required
def save_grades(eid):
    conn = get_db()
    row = conn.execute("SELECT course_id FROM enrollments WHERE id = ?", (eid,)).fetchone()
    if row is None:
        abort(404)
    try:
        notes = [parse_grade(request.form.get(k)) for k in ("nota1", "nota2", "nota3")]
    except ValueError as exc:
        msg = "La nota debe estar entre 0 y 20." if "entre" in str(exc) else "Ingresa notas numéricas válidas."
        flash(msg, "error")
        return redirect(url_for("main.course_detail", cid=row["course_id"]))
    conn.execute("UPDATE enrollments SET nota1=?, nota2=?, nota3=? WHERE id=?", (*notes, eid))
    conn.commit()
    flash("Notas guardadas.", "success")
    return redirect(url_for("main.course_detail", cid=row["course_id"]))
