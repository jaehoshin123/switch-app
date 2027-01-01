"""사용자 식별. 로그인 방식이 정해지면 current_user만 바꾸면 된다."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User

LOCAL_USER_ID = 1

Db = Annotated[Session, Depends(get_db)]


def current_user(db: Db) -> User:
    """아직 로그인이 없어 모든 요청을 이 PC의 사용자 한 명으로 본다."""
    user = db.get(User, LOCAL_USER_ID)
    if user is None:
        db.execute(
            insert(User)
            .values(id=LOCAL_USER_ID, timezone=settings.default_timezone)
            .on_conflict_do_nothing()
        )
        user = db.get_one(User, LOCAL_USER_ID)
    return user


CurrentUser = Annotated[User, Depends(current_user)]
