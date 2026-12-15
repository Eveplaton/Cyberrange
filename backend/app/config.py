from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///cyber.db"
    session_key: str = ""
    upload_dir: str = "uploads"


settings = Settings()
