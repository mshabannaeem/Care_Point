from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./carepoint.db"
    jwt_secret_key: str = "local-development-secret-change-me"
    jwt_expire_minutes: int = 720
    auto_create_tables: bool = True
    frontend_origins: str = "http://localhost:5173"
    upload_dir: str = "./uploads"
    llm_api_key: str = ""
    llm_model: str = "claude-3-5-haiku-latest"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = "appointments@carepoint.org"
    smtp_use_tls: bool = True
    email_webhook_secret: str = ""
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")


settings = Settings()
