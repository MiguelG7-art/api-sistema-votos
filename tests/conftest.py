"""Configuración compartida de las pruebas.

Las pruebas usan una base de datos SEPARADA (voting_db_test) para no tocar
los datos de desarrollo. Se crea sola si no existe.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app

# voting_db -> voting_db_test
TEST_DATABASE_URL = make_url(settings.database_url).set(
    database=make_url(settings.database_url).database + "_test"
)


def _create_test_database_if_missing() -> None:
    # Nos conectamos a la base "postgres" (siempre existe) para crear la de pruebas
    admin_engine = create_engine(
        TEST_DATABASE_URL.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with admin_engine.connect() as conn:
        exists = conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": TEST_DATABASE_URL.database},
        )
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{TEST_DATABASE_URL.database}"'))
    admin_engine.dispose()


_create_test_database_if_missing()
test_engine = create_engine(TEST_DATABASE_URL)
TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False)


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    """Crea las tablas una vez al inicio y las borra al final."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables():
    """Cada prueba empieza con las tablas vacías: las pruebas no dependen entre sí."""
    yield
    with test_engine.begin() as conn:
        conn.execute(text("TRUNCATE votes, voters, candidates RESTART IDENTITY"))


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    # Cambia la sesión de la app por una conectada a la base de pruebas
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client):
    response = client.post(
        "/auth/login",
        data={"username": settings.admin_username, "password": settings.admin_password},
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def create_voter(client, auth_headers):
    """Ayudante: crea un votante y devuelve el JSON de la respuesta."""

    def _create(document_number="10000001", name="Ana Gomez", email="ana@example.com"):
        response = client.post(
            "/voters",
            json={"document_number": document_number, "name": name, "email": email},
            headers=auth_headers,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create


@pytest.fixture
def create_candidate(client, auth_headers):
    """Ayudante: crea un candidato y devuelve el JSON de la respuesta."""

    def _create(document_number="20000001", name="Luis Perez", party="Verde"):
        response = client.post(
            "/candidates",
            json={"document_number": document_number, "name": name, "party": party},
            headers=auth_headers,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create
