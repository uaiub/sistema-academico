# 🎓 Sistema Académico

Puesto de trabajo digital para la gestión de **estudiantes, cursos y notas** de un instituto local.
Proyecto Integrador · Unidad *Despliegue y Operación (DevOps)*.

![CI](https://img.shields.io/badge/CI-GitHub%20Actions-4f46e5) ![Docker](https://img.shields.io/badge/Docker-Compose-2496ed) ![Python](https://img.shields.io/badge/Python-3.12-3776ab)

## Funcionalidades
- Inicio de sesión con roles: **admin** (gestiona todo) y **docente** (registra notas).
- Panel con indicadores, gráficos animados, cuadro de mérito y tasa de aprobación.
- CRUD de estudiantes y cursos, matrículas y acta de notas (N1, N2, N3) con promedio y estado automáticos.
- Boletín de notas imprimible por estudiante y acta imprimible por curso.
- Endpoints de operación: `GET /health`, `GET /version`, `GET /api/stats` (requiere sesión).
- Seguridad: contraseñas con hash, token CSRF, cabeceras de seguridad, contenedor sin root.

## Estructura
```
app/            Código de la aplicación (Flask + SQLite)
  templates/    Vistas HTML (Jinja2)      static/  CSS, JS e imágenes
tests/          Pruebas automáticas (pytest)
scripts/        verify.sh -> verificación post-despliegue
docs/           Documentación técnica (despliegue, incidencias, ramas)
.github/workflows/ci.yml   Pipeline de CI (GitHub Actions) · cd.yml publica imagen al crear un tag vX.Y.Z
.gitlab-ci.yml             Pipeline equivalente para GitLab
Dockerfile · docker-compose.yml · .env.example
```

## Ejecución con Docker (recomendado)
Requisitos: Docker y Docker Compose v2.

```bash
git clone <URL-DEL-REPOSITORIO> sistema-academico
cd sistema-academico
cp .env.example .env          # edita SECRET_KEY y las contraseñas
docker compose up -d --build  # construye y levanta
./scripts/verify.sh           # verificación post-despliegue
```
Abre http://localhost:8000 e ingresa con `admin` / el valor de `ADMIN_PASSWORD` de tu `.env`
(usuario `docente` / `DOCENTE_PASSWORD`).

Comandos útiles:
```bash
docker compose ps                 # estado y healthcheck
docker compose logs -f web        # logs en vivo
docker compose down               # detener (los datos persisten en el volumen)
docker compose down -v            # detener y borrar datos
```

## Ejecución local sin Docker
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m flask --app wsgi run --debug                # http://127.0.0.1:5000
# Credenciales por defecto: admin/admin123 y docente/docente123
```

## Pruebas y calidad
```bash
flake8 app tests wsgi.py
pytest -v
```

## Variables de entorno
| Variable | Descripción | Valor por defecto |
|---|---|---|
| `SECRET_KEY` | Clave de firma de sesiones | `cambia-esta-clave-en-produccion` |
| `ADMIN_PASSWORD` / `DOCENTE_PASSWORD` | Contraseñas iniciales | `admin123` / `docente123` |
| `APP_ENV` | Entorno: `development`, `testing`, `production` | `development` |
| `APP_VERSION` | Versión mostrada en la app y en `/version` | contenido de `VERSION` |
| `SEED_DEMO` | `1` carga datos de ejemplo si la base está vacía | `1` |
| `DATABASE_PATH` | Ruta del archivo SQLite | `instance/academico.db` (`/data/academico.db` en Docker) |
| `HOST_PORT` | Puerto publicado por Docker Compose | `8000` |

## Flujo de trabajo y versiones
Ramas `main` (producción) · `develop` (integración) · `feature/*`. Commits con el formato
`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`. Las versiones se etiquetan con `git tag vX.Y.Z`.
Más detalle en [`docs/`](docs/).

## Licencia
Uso académico.

## Caso del emprendimiento

### 1.1 Propuesta de valor y alcance
* **Contexto:** El Instituto Local es una institución local con aproximadamente 300 estudiantes y 25 docentes. La gestión académica se realiza en hojas de cálculo y cuadernos físicos.
* **Problemática:** Las notas se registran de forma duplicada, los promedios se calculan a mano con errores frecuentes, no hay un listado único de matriculados y emitir un boletín toma varios días.
* **Alcance del puesto de trabajo digital:** Sistema web para registrar estudiantes y cursos, matricular, ingresar notas (3 evaluaciones), calcular promedio y estado (Aprobado / Desaprobado / En curso) y emitir boletines y actas imprimibles. Acceso por roles: administrador y docente.
* **Propuesta de solución:** Aplicación web contenerizada con Docker, versionada en GitHub y validada automáticamente con un pipeline de CI en cada cambio, lo que permite desplegarla en cualquier equipo en minutos.
* **Requisitos técnicos:** Python 3.12, Flask, SQLite con volumen persistente, Docker Compose, navegador moderno. 1 CPU y 512 MB de RAM son suficientes.
* **Disponibilidad:** Horario de atención 7:00–22:00; objetivo de disponibilidad 99 %. Monitoreo mediante el endpoint /health y el healthcheck de Docker; reinicio automático (restart: unless-stopped).
* **Políticas básicas de operación:** Respaldo semanal del volumen de datos, contraseñas fuera del repositorio, cambios solo por Pull Request, versiones etiquetadas (vX.Y.Z) y rollback a la versión anterior si falla la verificación.

### 1.2 Definición de entornos
| Entorno | Propósito | Cómo se levanta | APP_ENV | Datos |
| :--- | :--- | :--- | :--- | :--- |
| Desarrollo | Programar y probar localmente | `flask --app wsgi run --debug` | `development` | SQLite local con datos demo |
| Pruebas | Validar cada cambio | `pytest` / job del CI | `testing` | Base temporal por prueba |
| Producción | Uso real del instituto | `docker compose up -d --build` | `production` | Volumen Docker `academico_data` |
