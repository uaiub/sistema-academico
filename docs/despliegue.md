# Manual de despliegue

## 1. Entornos
| Entorno | Cómo se levanta | `APP_ENV` | Datos |
|---|---|---|---|
| Desarrollo | `flask --app wsgi run --debug` | `development` | SQLite local (`instance/`) con datos demo |
| Pruebas | `pytest` / job `test` del CI | `testing` | Base temporal por prueba |
| Producción | `docker compose up -d --build` | `production` | Volumen Docker `academico_data` |

## 2. Despliegue paso a paso
1. `git clone` del repositorio y `git checkout vX.Y.Z` (versión a desplegar).
2. `cp .env.example .env` y definir `SECRET_KEY`, `ADMIN_PASSWORD`, `DOCENTE_PASSWORD`, `APP_VERSION`.
3. `docker compose up -d --build`.
4. `./scripts/verify.sh` → debe imprimir *Despliegue verificado correctamente*.
5. `docker compose ps` → estado `healthy`.

## 3. Actualizar a una nueva versión
```bash
git fetch --tags && git checkout v1.1.0
sed -i 's/^APP_VERSION=.*/APP_VERSION=1.1.0/' .env
docker compose up -d --build
./scripts/verify.sh
```
## 4. Volver a la versión anterior (rollback)
```bash
git checkout v1.0.0 && sed -i 's/^APP_VERSION=.*/APP_VERSION=1.0.0/' .env
docker compose up -d --build
```
## 5. Respaldo y restauración de datos
```bash
docker run --rm -v sistema-academico_academico_data:/data -v "$PWD":/backup alpine \
  tar czf /backup/respaldo-$(date +%F).tgz -C /data .
```
