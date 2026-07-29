from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Online Cinema API"
    database_url: str = "sqlite:///./online_cinema.db"
    secret_key: str = "change-me"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    frontend_success_url: str = "http://localhost:3000/payment/success"
    frontend_cancel_url: str = "http://localhost:3000/payment/cancel"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
