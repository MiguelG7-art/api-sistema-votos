"""Configuración compartida de las pruebas.

Las pruebas usan una base de datos SEPARADA (por defecto voting_db_test), que se
crea sola si no existe. Nunca se conectan a la base de desarrollo (voting_db).
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError

from app.config import settings

# 1) ANTES de importar el resto de la app, se cambia DATABASE_URL por la base de pruebas.
#    Así el engine, las sesiones de cada petición y el arranque de la app (init_db)
#    usan voting_db_test. Por eso estos imports van después (noqa: E402).
_main_url = make_url(settings.database_url)
TEST_DATABASE_URL = _main_url.set(database=f"{_main_url.database}_test")
settings.database_url = TEST_DATABASE_URL.render_as_string(hide_password=False)

from app.database import Base, connection_error_message, engine  # noqa: E402
from app.main import app  # noqa: E402

assert engine.url.database == TEST_DATABASE_URL.database, "Las pruebas deben usar la base de pruebas"


def _create_test_database_if_missing() -> None:
    # Nos conectamos a la base "postgres" (siempre existe) para crear la de pruebas
    admin_engine = create_engine(
        TEST_DATABASE_URL.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    try:
        with admin_engine.connect() as conn:
            exists = conn.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DATABASE_URL.database},
            )
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{TEST_DATABASE_URL.database}"'))
    except (OperationalError, UnicodeDecodeError) as exc:
        raise RuntimeError(connection_error_message("postgres")) from exc
    finally:
        admin_engine.dispose()


_create_test_database_if_missing()


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    """Crea las tablas una vez al inicio y las borra al final."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables():
    """Cada prueba empieza con las tablas vacías: las pruebas no dependen entre sí."""
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE votes, voters, candidates RESTART IDENTITY"))


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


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
