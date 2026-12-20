from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import VoteCreate, VoteResponse, VoteStatistics
from app.security import get_current_admin
from app.services import vote_service

router = APIRouter(prefix="/votes", tags=["Votes"])


@router.post(
    "",
    response_model=VoteResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)],
)
def cast_vote(data: VoteCreate, db: Session = Depends(get_db)):
    """Emitir un voto (voter_id + candidate_id). Cada votante vota una sola vez."""
    return vote_service.cast_vote(db, data)


# Protegido: muestra quién votó por quién (voto secreto)
@router.get("", response_model=list[VoteResponse], dependencies=[Depends(get_current_admin)])
def list_votes(db: Session = Depends(get_db)):
    """Obtener todos los votos emitidos."""
    return vote_service.list_votes(db)


@router.get("/statistics", response_model=VoteStatistics)
def get_statistics(db: Session = Depends(get_db)):
    """Estadísticas: votos y porcentaje por candidato, y total de votantes que votaron."""
    return vote_service.get_statistics(db)
