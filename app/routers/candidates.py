from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import CandidateCreate, CandidateResponse
from app.security import get_current_admin
from app.services import candidate_service

router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.post(
    "",
    response_model=CandidateResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)],
)
def create_candidate(data: CandidateCreate, db: Session = Depends(get_db)):
    """Registrar un nuevo candidato."""
    return candidate_service.create_candidate(db, data)


@router.get("", response_model=list[CandidateResponse])
def list_candidates(
    skip: int = Query(0, ge=0, description="Cuántos registros saltar"),
    limit: int = Query(10, ge=1, le=100, description="Cuántos registros traer (máx. 100)"),
    party: str | None = Query(None, max_length=100, description="Filtrar por partido"),
    name: str | None = Query(None, max_length=100, description="Buscar por nombre (parcial)"),
    db: Session = Depends(get_db),
):
    """Obtener la lista de candidatos, con paginación y filtros."""
    return candidate_service.list_candidates(db, skip, limit, party, name)


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate(candidate_id: int, db: Session = Depends(get_db)):
    """Obtener los detalles de un candidato por su ID."""
    return candidate_service.get_candidate(db, candidate_id)


@router.delete(
    "/{candidate_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin)],
)
def delete_candidate(candidate_id: int, db: Session = Depends(get_db)):
    """Eliminar un candidato. No se permite si ya recibió votos (409)."""
    candidate_service.delete_candidate(db, candidate_id)
