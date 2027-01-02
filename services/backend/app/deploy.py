"""인터넷에 배포할 때(Vercel) 쓰는 시작 파일. 공개용 설정을 켠 뒤 앱을 부른다."""

import os

os.environ.setdefault("COOKIE_SECURE", "true")
# Vercel이 직접 채우는 값이라 사용자가 꾸밀 수 없다.
os.environ.setdefault("CLIENT_IP_HEADER", "x-real-ip")
# 메일 계정을 넣기 전에는 비밀번호 찾기를 막는다.
os.environ.setdefault("SMTP_HOST", "")
os.environ.setdefault("LLM_API_KEY", os.environ.get("GEMINI_API_KEY", ""))

from app.main import app  # noqa: E402

__all__ = ["app"]
