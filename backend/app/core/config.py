from pydantic_settings import BaseSettings
from pydantic import ConfigDict


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env")

    DATABASE_URL: str
    FRONTEND_ORIGIN: str = "http://localhost:5173"


settings = Settings()
