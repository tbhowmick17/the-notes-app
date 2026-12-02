from pydantic_settings import BaseSettings

class Settings(BaseSettings):

    jwt_secret: str = "tech-interview-secret-2026"
    jwt_algorithm: str = "HS256"
    database_uri: str = "sqlite:///./notes.db"
    access_token_expire_minutes: int = 60

settings = Settings()