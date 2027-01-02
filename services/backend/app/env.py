"""배포한 곳의 환경 변수에서 DB 주소를 찾는다."""

import os


def find_database(suffix: str = "DATABASE_URL") -> str | None:
    """Neon을 연결할 때 이름 앞에 다른 말을 붙였어도(STORAGE_DATABASE_URL) 찾는다."""
    names = sorted((name for name in os.environ if name.endswith(suffix)), key=len)
    return next((os.environ[name] for name in names if os.environ[name]), None)
