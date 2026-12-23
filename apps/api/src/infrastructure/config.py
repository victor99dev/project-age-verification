"""Configuração da API carregada do ambiente (.env / variáveis de sistema)."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Ajustes operacionais da API (todas as chaves aceitam variável de ambiente)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    api_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_cors_origins: str = "http://localhost:3000,http://localhost:3001"

    database_url: str = (
        "postgresql+psycopg://age_verification:age_verification@localhost:5434/age_verification"
    )

    # Motor de decisão
    idade_minima_padrao: int = Field(default=18, ge=18, le=120)
    margem_decisao_anos: int = Field(default=2, ge=0, le=10)
    verificacao_expiracao_minutos: int = Field(default=15, ge=1, le=1440)

    # Laboratório experimental (Fases 2 e 3)
    modelos_dir: str = "models"
    # Qualidade da captura — espelha os limiares do gate do navegador
    # (iluminação 45..235/255; rosto mínimo max(110, 18% da largura)).
    qualidade_tamanho_rosto_min_px: int = Field(default=110, ge=32, le=1024)
    qualidade_nitidez_min: float = Field(default=40.0, ge=0.0)
    qualidade_iluminacao_min: int = Field(default=45, ge=0, le=255)
    qualidade_iluminacao_max: int = Field(default=235, ge=0, le=255)
    # Prova de vida: limiar do score ao vivo (probabilidade da classe real
    # do MiniFASNet V2) e mínimo de frames com rosto utilizável.
    liveness_limiar_padrao: float = Field(default=0.75, ge=0.0, le=1.0)
    liveness_min_frames_uteis: int = Field(default=6, ge=1, le=12)

    # Comprovante etário (JWT assimétrico)
    jwt_expiracao_minutos: int = Field(default=30, ge=1, le=1440)

    # Segurança
    upload_tamanho_max_mb: int = Field(default=8, ge=1, le=32)
    rate_limit_verificacoes_por_minuto: int = Field(default=20, ge=1, le=1000)

    log_level: str = "INFO"

    @property
    def cors_origins_list(self) -> list[str]:
        """Lista de origens autorizadas para CORS (restritiva por padrão)."""
        return [origem.strip() for origem in self.api_cors_origins.split(",") if origem.strip()]

    @property
    def upload_tamanho_max_bytes(self) -> int:
        return self.upload_tamanho_max_mb * 1024 * 1024

    @property
    def em_producao(self) -> bool:
        return self.api_env.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    """Instância única das configurações (cacheada)."""
    return Settings()
