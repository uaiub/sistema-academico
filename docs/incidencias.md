# Guía de resolución de incidencias

| Síntoma | Causa probable | Solución |
|---|---|---|
| `docker compose up` falla: *env file .env not found* | Falta crear `.env` | `cp .env.example .env` |
| Puerto 8000 ocupado | Otro servicio usa el puerto | Cambiar `HOST_PORT=8080` en `.env` y relanzar |
| Contenedor `unhealthy` | La app no arrancó | `docker compose logs web` y revisar el traceback |
| Error 400 al enviar un formulario | Sesión/token CSRF vencido | Recargar la página e intentar de nuevo |
| No puedo iniciar sesión | Contraseña distinta a `.env` | Las contraseñas solo se crean la 1ra vez: `docker compose down -v` y levantar de nuevo (borra datos) |
| `database is locked` | Escrituras simultáneas | Reintentar; la app espera hasta 15 s por el bloqueo |
| El pipeline falla en *flake8* | Estilo de código | Ejecutar `flake8 app tests wsgi.py` y corregir lo indicado |
| El pipeline falla en *pytest* | Una prueba rompe | Abrir el reporte `reporte-pruebas` (JUnit) del job |

### Incidencia: Fallo controlado en prueba unitaria de promedio (CI)
* **Síntoma:** El pipeline de GitHub Actions falló en el paso `Pruebas` (`pytest`), deteniendo la integración del Pull Request y marcando error en `tests/test_app.py` (`AssertionError: assert 12.0 == 99.0`).
* **Causa:** Aserción incorrecta introducida intencionalmente en `tests/test_app.py` para validar que el flujo de Integración Continua detecta regresiones antes de fusionar código a `develop`.
* **Solución:** Se corrigió el valor esperado en `tests/test_app.py` a `12.0`, se subió el commit de corrección y se verificó que todas las pruebas y el build de Docker volvieran a pasar en verde.
