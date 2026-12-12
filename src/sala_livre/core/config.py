from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://sala_livre:sala_livre@localhost:5432/sala_livre"
    jwt_secret: str
    jwt_algoritmo: str = "HS256"
    jwt_expiracao_minutos: int = 60
    fuso_horario: str = "America/Sao_Paulo"


settings = Settings()
