from typing import Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_WEAK_SECRET_KEYS = frozenset(
    {
        "dev-secret-key",
        "change-me-in-production",
        "secret",
        "secret_key",
        "changeme",
        "gerar-chave-aleatoria-com-pelo-menos-32-caracteres",
    }
)


class Settings(BaseSettings):
    """Configuração carregada exclusivamente de variáveis de ambiente / arquivo .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = Field(..., description="URL de conexão PostgreSQL")
    SECRET_KEY: str = Field(..., min_length=32, description="Chave secreta da aplicação")
    PORT: int = Field(default=8000, ge=1, le=65535)
    ENVIRONMENT: str = Field(default="development")

    @field_validator("SECRET_KEY")
    @classmethod
    def secret_key_nao_pode_ser_valor_fraco(cls, value: str) -> str:
        if value.strip().lower() in _WEAK_SECRET_KEYS:
            raise ValueError(
                "SECRET_KEY fraca ou placeholder detectada. "
                "Defina um valor único e aleatório no arquivo .env"
            )
        return value

    @model_validator(mode="after")
    def validar_segredos_em_producao(self) -> Self:
        if self.ENVIRONMENT.lower() != "production":
            return self

        if "locadora:locadora@" in self.DATABASE_URL:
            raise ValueError(
                "DATABASE_URL com credenciais padrão não é permitida em produção"
            )

        return self


settings = Settings()
