from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import ConflictError, NotFoundError
from app.models import Candidate, Vote, Voter
from app.schemas import CandidateCreate


def create_candidate(db: Session, data: CandidateCreate) -> Candidate:
    # Regla de negocio (al revés que en votantes): un votante no puede ser candidato.
    is_voter = db.scalar(select(Voter.id).where(Voter.document_number == data.document_number))
    if is_voter:
        raise ConflictError("This person is already registered as a voter")

    if db.scalar(
        select(Candidate.id).where(Candidate.document_number == data.document_number)
    ):
        raise ConflictError("A candidate with this document_number already exists")

    candidate = Candidate(**data.model_dump())
    db.add(candidate)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("A candidate with this document_number already exists")
    db.refresh(candidate)
    return candidate


def list_candidates(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    party: str | None = None,
    name: str | None = None,
) -> list[Candidate]:
    query = select(Candidate)
    if party:
        # Partido exacto, sin distinguir mayúsculas: "verde" encuentra "Verde"
        query = query.where(func.lower(Candidate.party) == party.strip().lower())
    if name:
        query = query.where(Candidate.name.icontains(name, autoescape=True))
    query = query.order_by(Candidate.id).offset(skip).limit(limit)
    return list(db.scalars(query))


def get_candidate(db: Session, candidate_id: int) -> Candidate:
    candidate = db.get(Candidate, candidate_id)
    if candidate is None:
        raise NotFoundError(f"Candidate with id {candidate_id} not found")
    return candidate


def delete_candidate(db: Session, candidate_id: int) -> None:
    candidate = get_candidate(db, candidate_id)
    # Se revisa la tabla votes (la fuente de verdad), no solo el contador.
    has_votes = db.scalar(select(Vote.id).where(Vote.candidate_id == candidate_id).limit(1))
    if has_votes:
        raise ConflictError("Cannot delete a candidate who has already received votes")
    db.delete(candidate)
    db.commit()
