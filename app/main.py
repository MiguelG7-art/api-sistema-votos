from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (registra las tablas en Base antes de create_all)
from app.database import Base, engine
from app.exceptions import ConflictError, NotFoundError
from app.routers import auth, candidates, voters, votes


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Al arrancar: crea las tablas que no existan (Alembic queda como mejora futura)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="API Sistema de Votaciones",
    description=(
        "API RESTful para gestionar votantes, candidatos y votos.\n\n"
        "**Para usar los endpoints protegidos, tienen un candado:** clic en **Authorize** "
        "con usuario `admin` y contraseña `admin123`."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# Traducción de errores de negocio a respuestas HTTP, en un solo lugar
@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError):
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, exc: ConflictError):
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


app.include_router(auth.router)
app.include_router(voters.router)
app.include_router(candidates.router)
app.include_router(votes.router)
