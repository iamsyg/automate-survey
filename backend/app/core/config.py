from pydantic_settings import BaseSettings
from pydantic import ConfigDict


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env")

    DATABASE_URL: str
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    SARVAM_API_KEY: str = ""

    # Twilio
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    TWILIO_NGROK_URL: str = ""  # e.g. https://xxxx.ngrok.io  (no trailing slash)


settings = Settings()
