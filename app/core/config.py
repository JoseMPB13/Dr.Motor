"""Configuración D01: claves explícitas y validadas fuera de desarrollo local."""

import hashlib
import secrets
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Huellas de valores publicados anteriormente. No contienen el valor original
# y evitan aceptar accidentalmente una clave histórica al pasar a producción.
CLAVES_PUBLICADAS_SHA256 = frozenset(('60ecfc83645454b6054fb53fe2bf32b7230eafd576c3bda0242e5c4b3466be12', '92809ab604c9377285fbbcf82c4f30db65f107ecfd7217c7e62c17a2b3be7633'))


class Settings(BaseSettings):
    """Carga configuración local sin ofrecer una clave compartida en producción."""

    PROJECT_NAME: str = "Taller Mecánico Management System"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = Field(default="sqlite:///./workshop.db", repr=False)
    ENVIRONMENT: Literal["development", "test", "staging", "production", "prod", "produccion"] = "development"
    SECRET_KEY: str = Field(default="", repr=False)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=True, hide_input_in_errors=True
    )

    @field_validator("ENVIRONMENT", mode="before")
    @classmethod
    def normalizar_entorno(cls, value):
        """Normaliza nombres conocidos; los desconocidos fallan por validación."""
        return value.strip().lower() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validar_clave_de_firma(self):
        """Exige configuración segura o genera una firma efímera solo en desarrollo.

        Returns:
            Settings: Configuración validada, sin conexión a servicios externos.

        Raises:
            ValueError: Falta una clave adecuada fuera de desarrollo.
        """
        if self.ENVIRONMENT == "development":
            if not self.SECRET_KEY:
                self.SECRET_KEY = secrets.token_urlsafe(48)
            return self

        clave = self.SECRET_KEY
        patrones = ("changeme", "change_me", "change-this", "change_this",
                    "secret_key", "super_secret", "default", "placeholder",
                    "development", "insecure", "replace", "your_")
        inadecuada = (
            len(clave.encode("utf-8")) < 32
            or len(set(clave)) < 8
            or any(c.isspace() for c in clave)
            or any(p in clave.lower() for p in patrones)
            or hashlib.sha256(clave.encode("utf-8")).hexdigest() in CLAVES_PUBLICADAS_SHA256
        )
        if inadecuada:
            # Nunca incluir la clave ni otros valores de configuración en el error.
            raise ValueError("SECRET_KEY debe ser explícita, aleatoria y no publicada fuera de desarrollo")
        return self


settings = Settings()
