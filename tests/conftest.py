import os
import shutil
import sys
import tempfile

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from config import firebase_config, settings  # noqa: E402
from tests.fake_firestore import FakeFirestore  # noqa: E402


@pytest.fixture
def fake_db(monkeypatch):
    db = FakeFirestore()
    firebase_config.set_db(db)
    yield db
    firebase_config.set_db(None)


@pytest.fixture
def upload_dir(monkeypatch):
    pasta = tempfile.mkdtemp()
    monkeypatch.setattr(settings, "UPLOAD_BASE_DIR", pasta)
    yield pasta
    shutil.rmtree(pasta, ignore_errors=True)


@pytest.fixture
def app(fake_db, upload_dir):
    from app import create_app

    application = create_app({"TESTING": True, "SECRET_KEY": "teste-chave"})
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def pegar_csrf(client, url="/login"):
    """Carrega uma página com formulário para obter o token CSRF da sessão."""
    html = client.get(url).get_data(as_text=True)
    marcador = 'name="csrf_token" value="'
    inicio = html.index(marcador) + len(marcador)
    return html[inicio: html.index('"', inicio)]


def cadastrar(client, email="maykol@gmail.com", senha="segredo123", sexo="masculino", idade="25", altura="1.75"):
    token = pegar_csrf(client, "/register")
    return client.post(
        "/register",
        data={
            "csrf_token": token,
            "nome": "Maykol Silva",
            "email": email,
            "idade": idade,
            "sexo": sexo,
            "altura": altura,
            "senha": senha,
        },
    )


def fazer_login(client, email="maykol@gmail.com", senha="segredo123"):
    token = pegar_csrf(client, "/login")
    return client.post("/login", data={"csrf_token": token, "email": email, "senha": senha})
