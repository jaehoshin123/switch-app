from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    default_timezone: str = "Asia/Seoul"


settings = Settings()
