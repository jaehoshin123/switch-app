from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    default_timezone: str = "Asia/Seoul"
    # https로 공개할 때는 반드시 켠다.
    cookie_secure: bool = False


settings = Settings()
