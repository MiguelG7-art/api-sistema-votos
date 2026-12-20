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
        raise ConflictError("Esta persona ya está registrada como candidato")

    if db.scalar(select(Voter.id).where(Voter.document_number == data.document_number)):
        raise ConflictError("Ya existe un votante con este número de documento")

    if db.scalar(select(Voter.id).where(Voter.email == data.email)):
        raise ConflictError("Ya existe un votante con este correo")

    voter = Voter(**data.model_dump())
    db.add(voter)
    try:
        db.commit()
    except IntegrityError:
        # Última barrera: si dos peticiones iguales llegan al mismo tiempo,
        # las dos pasan las validaciones de arriba, pero UNIQUE rechaza la segunda.
        db.rollback()
        raise ConflictError("Ya existe un votante con este número de documento o correo")
    db.refresh(voter)
    return voter


def list_voters(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    has_voted: bool | None = None,
    name: str | None = None,
) -> list[Voter]:
    query = select(Voter)
    # Los filtros solo se aplican si el cliente los envía
    if has_voted is not None:
        query = query.where(Voter.has_voted.is_(has_voted))
    if name:
        # Búsqueda parcial sin distinguir mayúsculas: "ana" encuentra "Ana Gómez"
        query = query.where(Voter.name.icontains(name, autoescape=True))
    # Paginación: ordenar es obligatorio para que las páginas sean estables
    query = query.order_by(Voter.id).offset(skip).limit(limit)
    return list(db.scalars(query))


def get_voter(db: Session, voter_id: int) -> Voter:
    voter = db.get(Voter, voter_id)
    if voter is None:
        raise NotFoundError(f"No existe un votante con id {voter_id}")
    return voter


def delete_voter(db: Session, voter_id: int) -> None:
    voter = get_voter(db, voter_id)
    # Decisión de diseño: un voto emitido no se toca, así que no se borra a quien ya votó.
    if voter.has_voted:
        raise ConflictError("No se puede eliminar un votante que ya votó")
    db.delete(voter)
    db.commit()
