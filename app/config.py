"""
config.py
Loads environment variables from .env and exposes them as a typed settings object.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gemini_api_key: str

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str
    smtp_password: str
    email_from_name: str = "SimplifIQ Team"

    google_sheets_id: str = ""
    google_drive_folder_id: str = ""
    google_service_account_json: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
