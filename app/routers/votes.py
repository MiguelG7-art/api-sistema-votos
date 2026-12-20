from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import VoteCreate, VoteResponse, VoteStatistics
from app.security import get_current_admin
from app.services import vote_service

router = APIRouter(prefix="/votes", tags=["Votos"])


@router.post(
    "",
    response_model=VoteResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)],
    summary="Emitir voto",
)
def cast_vote(data: VoteCreate, db: Session = Depends(get_db)):
    """Emite un voto (voter_id + candidate_id). Cada votante vota una sola vez.

    En una sola transacción: guarda el voto, marca al votante (has_voted)
    y suma 1 a los votos del candidato."""
    return vote_service.cast_vote(db, data)


# Protegido: muestra quién votó por quién (voto secreto)
@router.get(
    "",
    response_model=list[VoteResponse],
    dependencies=[Depends(get_current_admin)],
    summary="Listar votos",
)
def list_votes(db: Session = Depends(get_db)):
    """Obtiene todos los votos emitidos."""
    return vote_service.list_votes(db)


@router.get("/statistics", response_model=VoteStatistics, summary="Estadísticas")
def get_statistics(db: Session = Depends(get_db)):
    """Estadísticas de la votación: total y porcentaje de votos por candidato
    (de mayor a menor) y total de votantes que han votado. Es público."""
    return vote_service.get_statistics(db)
