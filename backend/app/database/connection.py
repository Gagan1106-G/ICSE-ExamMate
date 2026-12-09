from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    FRONTEND_URL: str = "http://localhost:5173"
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-6.2-sol"
    OPENAI_MAX_OUTPUT_TOKENS: int = 1200
    YOUTUBE_API_KEY: str | None = None

    # Optional, local-only semantic retrieval. Disabled by default so the
    # existing keyword retrieval continues unchanged until explicitly enabled.
    TUTOR_SEMANTIC_SEARCH_ENABLED: bool = False
    TUTOR_SEMANTIC_MODEL: str = "BAAI/bge-small-en-v1.5"
    TUTOR_SEMANTIC_MIN_SCORE: float = 0.35
    TUTOR_SEMANTIC_CACHE_SIZE: int = 3000

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()


engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
