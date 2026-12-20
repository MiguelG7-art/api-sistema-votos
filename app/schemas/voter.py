from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.validators import normalize_document_number


class VoterCreate(BaseModel):
    """Datos que el cliente envía para registrar un votante (POST /voters)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    document_number: str
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr

    @field_validator("document_number")
    @classmethod
    def normalize_document(cls, value: str) -> str:
        return normalize_document_number(value)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        # "Juan@Gmail.com" y "juan@gmail.com" son el mismo correo
        return value.lower()


class VoterResponse(BaseModel):
    """Datos que la API devuelve de un votante."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    document_number: str
    name: str
    email: str
    has_voted: bool
