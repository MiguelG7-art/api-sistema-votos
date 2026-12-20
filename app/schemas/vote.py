from pydantic import BaseModel, ConfigDict, Field


class VoteCreate(BaseModel):
    """Datos que el cliente envía para emitir un voto (POST /votes)."""

    voter_id: int = Field(gt=0)
    candidate_id: int = Field(gt=0)


class VoteResponse(BaseModel):
    """Datos que la API devuelve de un voto."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    voter_id: int
    candidate_id: int


class CandidateResult(BaseModel):
    """Resultado de un candidato dentro de las estadísticas."""

    candidate_id: int
    name: str
    party: str | None
    votes: int
    percentage: float


class VoteStatistics(BaseModel):
    """Respuesta de GET /votes/statistics."""

    total_votes: int
    total_voters_who_voted: int
    results: list[CandidateResult]
