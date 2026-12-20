from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import VoterCreate, VoterResponse
from app.security import get_current_admin
from app.services import voter_service

# Todos los endpoints de votantes requieren token: exponen datos personales (Habeas Data)
router = APIRouter(
    prefix="/voters", tags=["Votantes"], dependencies=[Depends(get_current_admin)]
)


@router.post(
    "",
    response_model=VoterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar votante",
)
def create_voter(data: VoterCreate, db: Session = Depends(get_db)):
    """Registra un nuevo votante. La cédula se normaliza (sin puntos ni espacios)
    y no puede pertenecer a un candidato."""
    return voter_service.create_voter(db, data)


@router.get("", response_model=list[VoterResponse], summary="Listar votantes")
def list_voters(
    skip: int = Query(0, ge=0, description="Cuántos registros saltar"),
    limit: int = Query(10, ge=1, le=100, description="Cuántos registros traer (máx. 100)"),
    has_voted: bool | None = Query(None, description="Filtrar por si ya votó"),
    name: str | None = Query(None, max_length=100, description="Buscar por nombre (parcial)"),
    db: Session = Depends(get_db),
):
    """Obtiene la lista de votantes, con paginación y filtros."""
    return voter_service.list_voters(db, skip, limit, has_voted, name)


@router.get("/{voter_id}", response_model=VoterResponse, summary="Obtener votante")
def get_voter(voter_id: int, db: Session = Depends(get_db)):
    """Obtiene los detalles de un votante por su ID."""
    return voter_service.get_voter(db, voter_id)


@router.delete(
    "/{voter_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar votante"
)
def delete_voter(voter_id: int, db: Session = Depends(get_db)):
    """Elimina un votante. No se permite si ya votó (409)."""
    voter_service.delete_voter(db, voter_id)
