from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str

    # JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # Único usuario administrador (no se pide registro de usuarios)
    admin_username: str
    admin_password: str

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
