"""Carga datos de demostración: 3 candidatos, 10 votantes y 8 votos.

Uso (desde la raíz del proyecto):
    python -m scripts.seed

ATENCIÓN: vacía las tablas antes de cargar los datos.
Usa los mismos services que la API, así que se aplican todas las reglas de negocio.
"""

from sqlalchemy import text

from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.schemas import CandidateCreate, VoteCreate, VoterCreate
from app.services import candidate_service, vote_service, voter_service

CANDIDATES = [
    ("52.111.222", "Laura Restrepo", "Partido Verde"),
    ("71.333.444", "Andrés Gómez", "Partido Azul"),
    ("43.555.666", "Camila Ortiz", None),
]

VOTERS = [
    ("1.020.300.401", "Juan Pérez", "juan.perez@example.com"),
    ("1.020.300.402", "María López", "maria.lopez@example.com"),
    ("1.020.300.403", "Carlos Ruiz", "carlos.ruiz@example.com"),
    ("1.020.300.404", "Ana Torres", "ana.torres@example.com"),
    ("1.020.300.405", "Pedro Díaz", "pedro.diaz@example.com"),
    ("1.020.300.406", "Sofía Vargas", "sofia.vargas@example.com"),
    ("1.020.300.407", "Diego Castro", "diego.castro@example.com"),
    ("1.020.300.408", "Valentina Rojas", "valentina.rojas@example.com"),
    ("1.020.300.409", "Felipe Moreno", "felipe.moreno@example.com"),
    ("1.020.300.410", "Isabela Herrera", "isabela.herrera@example.com"),
]

# (índice del votante, índice del candidato): 8 de los 10 votantes votan
VOTES = [(0, 0), (1, 0), (2, 1), (3, 0), (4, 1), (5, 0), (6, 2), (7, 1)]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.execute(text("TRUNCATE votes, voters, candidates RESTART IDENTITY"))
        db.commit()

        candidates = [
            candidate_service.create_candidate(
                db, CandidateCreate(document_number=doc, name=name, party=party)
            )
            for doc, name, party in CANDIDATES
        ]
        voters = [
            voter_service.create_voter(
                db, VoterCreate(document_number=doc, name=name, email=email)
            )
            for doc, name, email in VOTERS
        ]
        for voter_index, candidate_index in VOTES:
            vote_service.cast_vote(
                db,
                VoteCreate(
                    voter_id=voters[voter_index].id,
                    candidate_id=candidates[candidate_index].id,
                ),
            )

        print(f"Listo: {len(candidates)} candidatos, {len(voters)} votantes, {len(VOTES)} votos.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
