"""인터넷에 배포할 때(Vercel) 쓰는 시작 파일. 공개용 설정을 켠 뒤 앱을 부른다."""

import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse

os.environ.setdefault("COOKIE_SECURE", "true")
# Vercel이 직접 채우는 값이라 사용자가 꾸밀 수 없다.
os.environ.setdefault("CLIENT_IP_HEADER", "x-real-ip")
# 메일 계정을 넣기 전에는 비밀번호 찾기를 막는다.
os.environ.setdefault("SMTP_HOST", "")
os.environ.setdefault("LLM_API_KEY", os.environ.get("GEMINI_API_KEY", ""))


def find_database(suffix: str = "DATABASE_URL") -> str | None:
    """Neon을 연결할 때 이름 앞에 다른 말을 붙였어도(STORAGE_DATABASE_URL) 찾는다."""
    names = sorted((name for name in os.environ if name.endswith(suffix)), key=len)
    return next((os.environ[name] for name in names if os.environ[name]), None)


if url := find_database():
    os.environ["DATABASE_URL"] = url
    from app.main import app
else:
    # DB를 연결하기 전에도 무엇이 빠졌는지 알 수 있게 한다.
    app = FastAPI()

    @app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def no_database(path: str) -> JSONResponse:
        return JSONResponse({"detail": "아직 DB가 연결되지 않았어요."}, status_code=503)
