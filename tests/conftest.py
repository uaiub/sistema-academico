import re

import pytest

from app import create_app


@pytest.fixture()
def app(tmp_path):
    return create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.db"),
        "SECRET_KEY": "test",
        "SEED_DEMO": True,
    })


class Client:
    """Cliente de pruebas que maneja automáticamente el token CSRF."""

    def __init__(self, app):
        self.c = app.test_client()

    def token(self, path="/login"):
        html = self.c.get(path).get_data(as_text=True)
        m = re.search(r'name="csrf_token" value="([a-f0-9]+)"', html)
        return m.group(1)

    def login(self, user="admin", pwd="admin123"):
        return self.c.post("/login", data={"username": user, "password": pwd, "csrf_token": self.token()})

    def post(self, path, data=None, page="/"):
        data = dict(data or {})
        data["csrf_token"] = self.token(page)
        return self.c.post(path, data=data)

    def get(self, path):
        return self.c.get(path)


@pytest.fixture()
def admin(app):
    c = Client(app)
    c.login()
    return c


@pytest.fixture()
def docente(app):
    c = Client(app)
    c.login("docente", "docente123")
    return c
