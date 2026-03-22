from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str
    api_base_url: str
    webapp_url: str = ""
    subscription_check: bool = True

    model_config = SettingsConfigDict(
        extra="ignore",
    )


settings = Settings()
