from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import ConflictError, NotFoundError
from app.models import Candidate, Voter
from app.schemas import VoterCreate


def create_voter(db: Session, data: VoterCreate) -> Voter:
    # Regla de negocio: una persona no puede ser votante y candidato a la vez.
    # UNIQUE no sirve entre dos tablas, por eso se valida aquí, en el service.
    is_candidate = db.scalar(
        select(Candidate.id).where(Candidate.document_number == data.document_number)
    )
    if is_candidate:
        raise ConflictError("This person is already registered as a candidate")

    if db.scalar(select(Voter.id).where(Voter.document_number == data.document_number)):
        raise ConflictError("A voter with this document_number already exists")

    if db.scalar(select(Voter.id).where(Voter.email == data.email)):
        raise ConflictError("A voter with this email already exists")

    voter = Voter(**data.model_dump())
    db.add(voter)
    try:
        db.commit()
    except IntegrityError:
        # Última barrera: si dos peticiones iguales llegan al mismo tiempo,
        # las dos pasan las validaciones de arriba, pero UNIQUE rechaza la segunda.
        db.rollback()
        raise ConflictError("A voter with this document_number or email already exists")
    db.refresh(voter)
    return voter


def list_voters(db: Session) -> list[Voter]:
    return list(db.scalars(select(Voter).order_by(Voter.id)))


def get_voter(db: Session, voter_id: int) -> Voter:
    voter = db.get(Voter, voter_id)
    if voter is None:
        raise NotFoundError(f"Voter with id {voter_id} not found")
    return voter


def delete_voter(db: Session, voter_id: int) -> None:
    voter = get_voter(db, voter_id)
    # Decisión de diseño: un voto emitido no se toca, así que no se borra a quien ya votó.
    if voter.has_voted:
        raise ConflictError("Cannot delete a voter who has already voted")
    db.delete(voter)
    db.commit()
