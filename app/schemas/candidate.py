from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.validators import normalize_document_number


class CandidateCreate(BaseModel):
    """Datos que el cliente envía para registrar un candidato (POST /candidates)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    document_number: str
    name: str = Field(min_length=1, max_length=100)
    party: str | None = Field(default=None, max_length=100)

    @field_validator("document_number")
    @classmethod
    def normalize_document(cls, value: str) -> str:
        return normalize_document_number(value)

    @field_validator("party")
    @classmethod
    def empty_party_to_none(cls, value: str | None) -> str | None:
        # Un partido vacío ("") significa "sin partido": se guarda como NULL
        return value or None


class CandidateResponse(BaseModel):
    """Datos que la API devuelve de un candidato."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    document_number: str
    name: str
    party: str | None
    votes: int
