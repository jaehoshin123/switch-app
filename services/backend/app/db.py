from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)


def get_db() -> Iterator[Session]:
    """요청 하나가 트랜잭션 하나다. 오류가 나면 모두 되돌린다."""
    with Session(engine) as db, db.begin():
        yield db
