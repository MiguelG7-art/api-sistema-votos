from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.schemas.auth import Token
from app.security import authenticate_admin, create_access_token

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=Token, summary="Iniciar sesión")
def login(form: OAuth2PasswordRequestForm = Depends()):
    """Inicia sesión como administrador y devuelve un token JWT (válido 60 minutos).

    Usa formulario (username, password) según el estándar OAuth2,
    así funciona también el botón "Authorize" de Swagger."""
    if not authenticate_admin(form.username, form.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(form.username))
