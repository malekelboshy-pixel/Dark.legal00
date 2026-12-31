from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_api_key: str
    database_url: str = "sqlite:///./dark_shield.db"
    upload_dir: str = "./uploads"
    max_upload_mb: int = 10
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
