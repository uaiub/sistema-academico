"""Reglas de negocio: promedios, estados y estadísticas."""
APPROVAL_GRADE = 11.0  # escala vigesimal (0-20)


def average(n1, n2, n3):
    values = [n for n in (n1, n2, n3) if n is not None]
    if not values:
        return None
    return round(sum(values) / len(values), 1)


def status(n1, n2, n3):
    if None in (n1, n2, n3):
        return "En curso"
    return "Aprobado" if average(n1, n2, n3) >= APPROVAL_GRADE else "Desaprobado"


def enrich(row):
    """Convierte una fila de matrícula en dict con promedio y estado."""
    data = dict(row)
    data["promedio"] = average(data["nota1"], data["nota2"], data["nota3"])
    data["estado"] = status(data["nota1"], data["nota2"], data["nota3"])
    return data


def parse_grade(raw):
    """'' -> None; '14,5' -> 14.5; valores fuera de 0-20 lanzan ValueError."""
    raw = (raw or "").strip().replace(",", ".")
    if raw == "":
        return None
    value = float(raw)
    if not 0 <= value <= 20:
        raise ValueError("La nota debe estar entre 0 y 20")
    return round(value, 1)


def dashboard_stats(conn):
    totals = {
        "students": conn.execute("SELECT COUNT(*) FROM students").fetchone()[0],
        "courses": conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
        "enrollments": conn.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0],
    }
    rows = [enrich(r) for r in conn.execute("SELECT * FROM enrollments")]
    avgs = [r["promedio"] for r in rows if r["promedio"] is not None]
    totals["average"] = round(sum(avgs) / len(avgs), 1) if avgs else 0.0
    counts = {"Aprobado": 0, "Desaprobado": 0, "En curso": 0}
    for r in rows:
        counts[r["estado"]] += 1
    closed = counts["Aprobado"] + counts["Desaprobado"]
    totals["approval_rate"] = round(100 * counts["Aprobado"] / closed) if closed else 0
    totals["status_counts"] = counts

    per_course = []
    for c in conn.execute("SELECT id, code, name FROM courses ORDER BY code"):
        ps = [
            enrich(r)["promedio"]
            for r in conn.execute("SELECT * FROM enrollments WHERE course_id = ?", (c["id"],))
        ]
        ps = [p for p in ps if p is not None]
        per_course.append(
            {"code": c["code"], "name": c["name"], "average": round(sum(ps) / len(ps), 1) if ps else 0.0}
        )
    totals["per_course"] = per_course

    ranking = []
    for s in conn.execute("SELECT id, first_name, last_name, career FROM students"):
        ps = [
            enrich(r)["promedio"]
            for r in conn.execute("SELECT * FROM enrollments WHERE student_id = ?", (s["id"],))
        ]
        ps = [p for p in ps if p is not None]
        if ps:
            ranking.append(
                {
                    "id": s["id"],
                    "name": f"{s['first_name']} {s['last_name']}",
                    "career": s["career"],
                    "average": round(sum(ps) / len(ps), 1),
                }
            )
    ranking.sort(key=lambda x: x["average"], reverse=True)
    totals["top_students"] = ranking[:5]
    return totals
