import pytest
from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import Usuario
from config import TestingConfig


@pytest.fixture
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db_session(app):
    return db.session


@pytest.fixture
def admin_token_headers(client, db_session):
    admin = Usuario(
        nome="Admin Teste",
        email="admin.teste@uemg.br",
        senha_hash=generate_password_hash("Admin123"),
        role="admin",
    )
    db_session.add(admin)
    db_session.commit()

    resp = client.post(
        "/api/login",
        json={"email": "admin.teste@uemg.br", "senha": "Admin123"},
    )
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
