from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url)

SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def connection_error_message(database: str) -> str:
    return (
        f"No se pudo conectar a PostgreSQL (base '{database}'). Revisa que el servicio "
        "esté corriendo, que la base exista y que el usuario y la contraseña de "
        "DATABASE_URL en .env sean correctos. "
        "Nota: en Windows con PostgreSQL en español, psycopg2 muestra un "
        "UnicodeDecodeError en lugar del mensaje real del servidor."
    )


def init_db() -> None:
    """Crea las tablas que no existan. Si no hay conexión, explica qué revisar."""
    try:
        Base.metadata.create_all(bind=engine)
    except (OperationalError, UnicodeDecodeError) as exc:
        raise RuntimeError(connection_error_message(engine.url.database)) from exc
