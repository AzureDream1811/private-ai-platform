from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ---- App ----
    APP_NAME: str = "Private AI Platform"
    APP_ENV: str = "development"
    SECRET_KEY: str
    HASHING_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # ---- PostgreSQL ----
    POSTGRES_HOST: str
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_PORT: int = 5432

    # ---- Redis ----
    REDIS_URL: str
    REDIS_PORT: int = 6379

    # ---- Storage / giới hạn tệp ----
    STORAGE_PATH: str
    MAX_PDF_MB: int = 50
    MAX_IMAGE_MB: int = 10
    MAX_AUDIO_MB: int = 200

    # ---- Nhà cung cấp AI (điền ở các bước sau) ----
    # LLM_API_KEY=
    # STT_API_KEY=
    # EMBEDDING_MODEL=

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore


settings = get_settings()
