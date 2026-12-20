import re

# Después de normalizar: solo letras mayúsculas y dígitos, entre 5 y 20 caracteres.
# Acepta cédulas (solo dígitos) y también pasaportes o cédulas de extranjería (con letras).
DOCUMENT_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


def normalize_document_number(value: str) -> str:
    """Quita puntos, espacios y guiones, pasa a mayúsculas y valida el formato.

    "1.023.456.789 " -> "1023456789"
    "ab-123456"      -> "AB123456"
    """
    normalized = re.sub(r"[.\s-]", "", value).upper()
    if not DOCUMENT_PATTERN.fullmatch(normalized):
        raise ValueError(
            "document_number must contain 5 to 20 letters or digits "
            "(dots, spaces and hyphens are ignored)"
        )
    return normalized
