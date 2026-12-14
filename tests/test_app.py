from app.db import get_db
from app.services import average, parse_grade, status


# ------------------------------------------------------------ reglas de negocio
def test_average_and_status():
    assert average(10, 12, 14) == 12.0
    assert average(None, None, None) is None
    assert average(15, None, None) == 15.0
    assert status(10, 10, 10) == "Desaprobado"
    assert status(11, 11, 11) == "Aprobado"
    assert status(15, None, 15) == "En curso"


def test_parse_grade():
    assert parse_grade("") is None
    assert parse_grade("14,5") == 14.5
    assert parse_grade(" 20 ") == 20.0
    for bad in ("21", "-1", "abc"):
        try:
            parse_grade(bad)
            raise AssertionError("debió fallar")
        except ValueError:
            pass


# ------------------------------------------------------------------- operación
def test_health_and_version(app):
    c = app.test_client()
    r = c.get("/health")
    assert r.status_code == 200
    body = r.get_json()
    assert body["status"] == "ok" and body["database"] == "ok"
    assert c.get("/version").get_json()["version"] == app.config["APP_VERSION"]


# ---------------------------------------------------------------- autenticación
def test_requires_login(app):
    c = app.test_client()
    for path in ("/", "/students", "/courses", "/api/stats"):
        r = c.get(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_login_ok_and_wrong_password(app):
    from tests.conftest import Client
    c = Client(app)
    assert c.login("admin", "mala").status_code == 200  # vuelve al formulario con error
    r = c.login()
    assert r.status_code == 302
    assert c.get("/").status_code == 200


def test_csrf_blocks_post_without_token(app):
    r = app.test_client().post("/login", data={"username": "admin", "password": "admin123"})
    assert r.status_code == 400


def test_open_redirect_is_blocked(app):
    from tests.conftest import Client
    c = Client(app)
    r = c.c.post("/login?next=//evil.com", data={"username": "admin", "password": "admin123", "csrf_token": c.token()})
    assert r.status_code == 302 and "evil.com" not in r.headers["Location"]


# ------------------------------------------------------------------ páginas
def test_pages_render(admin):
    for path in ("/", "/students", "/students?q=Lucía", "/courses", "/students/1", "/courses/1", "/api/stats"):
        assert admin.get(path).status_code == 200, path
    assert admin.get("/students/9999").status_code == 404
    assert admin.get("/courses/9999").status_code == 404


def test_stats_shape(admin):
    s = admin.get("/api/stats").get_json()
    assert s["students"] == 12 and s["courses"] == 6 and s["enrollments"] == 48
    assert 0 <= s["approval_rate"] <= 100 and len(s["per_course"]) == 6


# -------------------------------------------------------------- estudiantes CRUD
def test_student_crud(admin, app):
    data = {"code": "20269999", "first_name": "Ana", "last_name": "Pérez", "email": "ana@x.pe", "career": "Contabilidad"}
    assert admin.post("/students/new", data, "/students").status_code == 302
    with app.app_context():
        row = get_db().execute("SELECT * FROM students WHERE code='20269999'").fetchone()
        sid = row["id"]
    # duplicado
    admin.post("/students/new", data, "/students")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM students WHERE code='20269999'").fetchone()[0] == 1
    data["first_name"] = "Ana María"
    admin.post(f"/students/{sid}/edit", data, "/students")
    with app.app_context():
        assert get_db().execute("SELECT first_name FROM students WHERE id=?", (sid,)).fetchone()[0] == "Ana María"
    admin.post(f"/students/{sid}/delete", {}, "/students")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM students WHERE id=?", (sid,)).fetchone()[0] == 0


def test_student_validation(admin, app):
    bad = {"code": "", "first_name": "A", "last_name": "B", "email": "no-es-correo", "career": "Otra"}
    admin.post("/students/new", bad, "/students")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM students").fetchone()[0] == 12


# ----------------------------------------------------------- cursos y notas
def test_course_crud_and_enroll(admin, app):
    admin.post("/courses/new", {"code": "TST1", "name": "Curso Prueba", "credits": "3", "teacher": "Doc", "period": "2026-II"}, "/courses")
    with app.app_context():
        cid = get_db().execute("SELECT id FROM courses WHERE code='TST1'").fetchone()[0]
    admin.post(f"/courses/{cid}/enroll", {"student_id": "1"}, f"/courses/{cid}")
    admin.post(f"/courses/{cid}/enroll", {"student_id": "1"}, f"/courses/{cid}")  # duplicada
    with app.app_context():
        n = get_db().execute("SELECT COUNT(*) FROM enrollments WHERE course_id=?", (cid,)).fetchone()[0]
        eid = get_db().execute("SELECT id FROM enrollments WHERE course_id=?", (cid,)).fetchone()[0]
    assert n == 1
    admin.post(f"/enrollments/{eid}/grades", {"nota1": "12", "nota2": "14,5", "nota3": "16"}, f"/courses/{cid}")
    with app.app_context():
        r = get_db().execute("SELECT * FROM enrollments WHERE id=?", (eid,)).fetchone()
        assert (r["nota1"], r["nota2"], r["nota3"]) == (12.0, 14.5, 16.0)
    admin.post(f"/enrollments/{eid}/grades", {"nota1": "25", "nota2": "", "nota3": ""}, f"/courses/{cid}")
    with app.app_context():  # nota inválida: no cambia
        assert get_db().execute("SELECT nota1 FROM enrollments WHERE id=?", (eid,)).fetchone()[0] == 12.0
    admin.post(f"/courses/{cid}/delete", {}, "/courses")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM enrollments WHERE course_id=?", (cid,)).fetchone()[0] == 0


# ---------------------------------------------------------------------- roles
def test_docente_can_grade_but_not_manage(docente, app):
    assert docente.get("/courses/1").status_code == 200
    r = docente.post("/students/new", {"code": "X", "first_name": "a", "last_name": "b", "email": "a@b.co", "career": "Contabilidad"}, "/students")
    assert r.status_code == 403
    with app.app_context():
        eid = get_db().execute("SELECT id FROM enrollments LIMIT 1").fetchone()[0]
        cid = get_db().execute("SELECT course_id FROM enrollments WHERE id=?", (eid,)).fetchone()[0]
    r = docente.post(f"/enrollments/{eid}/grades", {"nota1": "13", "nota2": "13", "nota3": "13"}, f"/courses/{cid}")
    assert r.status_code == 302
    with app.app_context():
        assert get_db().execute("SELECT nota1 FROM enrollments WHERE id=?", (eid,)).fetchone()[0] == 13.0


def test_logout(admin):
    assert admin.post("/logout", {}, "/").status_code == 302
    assert admin.get("/students").status_code == 302


def test_404_page_for_anonymous(app):
    r = app.test_client().get("/no-existe")
    assert r.status_code == 404 and b"no encontrada" in r.data
