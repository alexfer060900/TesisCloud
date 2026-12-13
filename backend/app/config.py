from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pathlib import Path
import os


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_extra="")

    DATABASE_URL: str = "postgresql+asyncpg://plataforma_db_yb9k_user:ry36b6KrQTFPVenPZE33AhCvgu6NW8f0@dpg-dcco44q9lscs738td3o0-a/plataforma_db_yb9k"
    SECRET_KEY: str = "cambiar-esta-clave-secreta-en-produccion"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    GOOGLE_API_KEY: str = ""

    WHISPER_MODEL_SIZE: str = "large-v3"
    WHISPER_DEVICE: str = "cpu"
    WHISPER_COMPUTE_TYPE: str = "int8"

    HUGGINGFACE_TOKEN: str = ""

    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    AWS_S3_BUCKET: str = "plataforma-judicial-audios"
    AWS_S3_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=[
            str(BASE_DIR / "backend" / ".env"),
            str(BASE_DIR / ".env"),
        ],
        precedence="last",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
