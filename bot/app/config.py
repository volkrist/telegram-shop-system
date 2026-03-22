from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str
    api_base_url: str
    # Public HTTPS URL of the Next.js WebApp (BotFather / WebApp button). Empty = hide "Открыть магазин".
    webapp_url: str = ""
    # Set SUBSCRIPTION_CHECK=false in .env to skip required-channel checks (local testing).
    subscription_check: bool = True

    model_config = SettingsConfigDict(
        extra="ignore",
    )


settings = Settings()

