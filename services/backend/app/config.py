from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    default_timezone: str = "Asia/Seoul"
    # https로 공개할 때는 반드시 켠다.
    cookie_secure: bool = False
    # 접속한 사람의 IP가 담긴 헤더. 배포한 곳이 믿을 수 있게 채워 줄 때만 넣는다.
    client_ip_header: str = ""
    # 기본값은 이 PC에서만 열리는 메일함(Mailpit)이다. 계정을 넣으면 암호화 연결(STARTTLS)로 보낸다.
    smtp_host: str = "127.0.0.1"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = "Switch <no-reply@switch.localhost>"

    # 비어 있으면 정답과 똑같은지만 본다.
    llm_api_key: str = ""
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    # 앞 모델의 무료 한도를 다 썼거나 붐비면 다음 모델을 쓴다.
    llm_models: str = "gemini-3.5-flash-lite,gemini-3.1-flash-lite"

    # AI에 묻는 횟수의 하루 한도: 한 사람, 모두 합쳐서
    ai_daily_per_user: int = 300
    ai_daily_total: int = 1500

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        """Neon 같은 곳에서 주는 주소는 postgresql://로 시작한다."""
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url


settings = Settings()
