from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    default_timezone: str = "Asia/Seoul"
    # https로 공개할 때는 반드시 켠다.
    cookie_secure: bool = False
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


settings = Settings()
