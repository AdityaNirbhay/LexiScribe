from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./lexiscribe.db"
    secret_key: str = "CHANGE_ME_IN_PRODUCTION_USE_DOT_ENV"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 1 day
    whisper_model_size: str = "base"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    chunk_accumulate_seconds: float = 2.0

    class Config:
        env_file = ".env"


settings = Settings()
