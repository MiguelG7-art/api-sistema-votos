from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import VoterCreate, VoterResponse
from app.services import voter_service

router = APIRouter(prefix="/voters", tags=["Voters"])


@router.post("", response_model=VoterResponse, status_code=status.HTTP_201_CREATED)
def create_voter(data: VoterCreate, db: Session = Depends(get_db)):
    """Registrar un nuevo votante."""
    return voter_service.create_voter(db, data)


@router.get("", response_model=list[VoterResponse])
def list_voters(db: Session = Depends(get_db)):
    """Obtener la lista de votantes."""
    return voter_service.list_voters(db)


@router.get("/{voter_id}", response_model=VoterResponse)
def get_voter(voter_id: int, db: Session = Depends(get_db)):
    """Obtener los detalles de un votante por su ID."""
    return voter_service.get_voter(db, voter_id)


@router.delete("/{voter_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_voter(voter_id: int, db: Session = Depends(get_db)):
    """Eliminar un votante. No se permite si ya votó (409)."""
    voter_service.delete_voter(db, voter_id)
