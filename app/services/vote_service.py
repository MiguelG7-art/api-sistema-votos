from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import ConflictError, NotFoundError
from app.models import Candidate, Vote, Voter
from app.schemas import CandidateResult, VoteCreate, VoteStatistics


def cast_vote(db: Session, data: VoteCreate) -> Vote:
    """Emite un voto. Todo ocurre en UNA transacción: o pasa todo o no pasa nada."""

    # with_for_update = SELECT ... FOR UPDATE: bloquea la fila del votante hasta el commit.
    # Si llegan dos votos del mismo votante a la vez, el segundo espera al primero
    # y luego ve has_voted = True.
    voter = db.get(Voter, data.voter_id, with_for_update=True)
    if voter is None:
        raise NotFoundError(f"Voter with id {data.voter_id} not found")

    candidate = db.get(Candidate, data.candidate_id)
    if candidate is None:
        raise NotFoundError(f"Candidate with id {data.candidate_id} not found")

    # Primera barrera del voto único
    if voter.has_voted:
        raise ConflictError(f"Voter with id {data.voter_id} has already voted")

    # Las 3 operaciones de la transacción:
    vote = Vote(voter_id=voter.id, candidate_id=candidate.id)
    db.add(vote)                                # 1. guardar el voto (la papeleta en la urna)
    voter.has_voted = True                      # 2. marcar al votante
    candidate.votes = Candidate.votes + 1       # 3. sumar en la pizarra
    # Ojo: "Candidate.votes + 1" (la clase, no el objeto) genera en SQL
    # UPDATE candidates SET votes = votes + 1, que es atómico en la base de datos.
    # Así dos votos simultáneos por el mismo candidato no se pisan.

    try:
        db.commit()                             # confirma las 3 operaciones juntas
    except IntegrityError:
        # Segunda barrera: UNIQUE(voter_id) en la tabla votes
        db.rollback()                           # deshace las 3 operaciones juntas
        raise ConflictError(f"Voter with id {data.voter_id} has already voted")

    db.refresh(vote)
    return vote


def list_votes(db: Session) -> list[Vote]:
    return list(db.scalars(select(Vote).order_by(Vote.id)))


def get_statistics(db: Session) -> VoteStatistics:
    total_votes = db.scalar(select(func.count(Vote.id)))
    total_voters_who_voted = db.scalar(
        select(func.count(Voter.id)).where(Voter.has_voted.is_(True))
    )

    # Escrutinio oficial: se cuentan las papeletas de la tabla votes (fuente de verdad).
    # OUTER JOIN para que aparezcan también los candidatos con 0 votos.
    vote_count = func.count(Vote.id)
    rows = db.execute(
        select(Candidate, vote_count)
        .outerjoin(Vote, Vote.candidate_id == Candidate.id)
        .group_by(Candidate.id)
        .order_by(vote_count.desc(), Candidate.name)
    ).all()

    results = [
        CandidateResult(
            candidate_id=candidate.id,
            name=candidate.name,
            party=candidate.party,
            votes=votes,
            # Si nadie ha votado, el porcentaje es 0 (evita dividir por cero)
            percentage=round(votes / total_votes * 100, 2) if total_votes else 0.0,
        )
        for candidate, votes in rows
    ]

    return VoteStatistics(
        total_votes=total_votes,
        total_voters_who_voted=total_voters_who_voted,
        results=results,
    )
