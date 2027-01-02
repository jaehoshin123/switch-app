"""횟수 제한. 비밀번호 맞혀 보기와 무료 AI 한도를 다 쓰는 것을 막는다."""

import hashlib
import random
from datetime import timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy import text

from app.config import settings
from app.db import engine

HIT = text("""
    INSERT INTO rate_limits AS r (key, count, reset_at) VALUES (:key, 1, now() + :window)
    ON CONFLICT (key) DO UPDATE SET
        count = CASE WHEN r.reset_at <= now() THEN 1 ELSE r.count + 1 END,
        reset_at = CASE WHEN r.reset_at <= now() THEN excluded.reset_at ELSE r.reset_at END
    RETURNING count
""")
CLEAN = text("""
    DELETE FROM rate_limits WHERE key IN (
        SELECT key FROM rate_limits WHERE reset_at <= now() LIMIT 1000 FOR UPDATE SKIP LOCKED
    )
""")


def allowed(name: str, who: str | int, limit: int, window: timedelta) -> bool:
    """한 번 세고, 아직 한도 안이면 True. 요청이 실패해도 센 것은 남게 따로 저장한다."""
    # IP와 아이디를 그대로 남기지 않는다.
    key = hashlib.sha256(f"{name}:{who}".encode()).hexdigest()
    with engine.begin() as connection:
        count = connection.scalar(HIT, {"key": key, "window": window})
        if random.random() < 0.01:
            connection.execute(CLEAN)
    return count <= limit


def check(name: str, who: str | int | None, limit: int, window: timedelta) -> None:
    if who is not None and not allowed(name, who, limit, window):
        raise HTTPException(429, "너무 여러 번 시도했어요. 잠시 뒤 다시 시도해 주세요.")


def client_ip(request: Request) -> str | None:
    """배포한 서버에서만 안다. 이 PC에서는 모두 웹 서버의 주소로 보여서 쓰지 않는다."""
    return request.headers.get(settings.client_ip_header) if settings.client_ip_header else None


ClientIp = Annotated[str | None, Depends(client_ip)]
