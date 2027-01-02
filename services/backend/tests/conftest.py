"""실제 PostgreSQL에서 돌린다. DATABASE_URL 이름 뒤에 _test를 붙인 별도 DB를 쓴다."""

import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from dotenv import dotenv_values
from sqlalchemy import create_engine, make_url, text

BACKEND = Path(__file__).parent.parent
TEST_SEEDS = Path(__file__).parent / "seeds"


def base_url():
    if url := os.environ.get("DATABASE_URL"):
        return make_url(url)
    env = dotenv_values(BACKEND.parents[1] / ".env")
    return make_url("postgresql+psycopg://switch@127.0.0.1/switch").set(
        password=env["POSTGRES_PASSWORD"], port=int(env.get("DB_PORT") or 5433)
    )


_base = base_url()
_test = _base.set(database=f"{_base.database}_test")
# 테스트에서는 진짜 AI를 부르지 않는다.
os.environ["LLM_API_KEY"] = ""
os.environ["DATABASE_URL"] = _test.render_as_string(hide_password=False)


@pytest.fixture(scope="session", autouse=True)
def database():
    admin = create_engine(_base, isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text(f'DROP DATABASE IF EXISTS "{_test.database}" WITH (FORCE)'))
        c.execute(text(f'CREATE DATABASE "{_test.database}"'))
    from alembic import command
    from alembic.config import Config

    from app import seed
    from app.db import engine

    # 실제 콘텐츠는 계속 늘어나므로 출제 규칙은 작은 고정 콘텐츠로 확인한다.
    seed.SEEDS = TEST_SEEDS
    command.upgrade(Config(BACKEND / "alembic.ini"), "head")
    seed.main()
    yield
    engine.dispose()
    with admin.connect() as c:
        c.execute(text(f'DROP DATABASE "{_test.database}" WITH (FORCE)'))
    admin.dispose()


class Clock:
    def __init__(self):
        self.now = datetime(2027, 1, 5, 12, tzinfo=ZoneInfo("Asia/Seoul"))

    def forward(self, **kwargs):
        self.now += timedelta(**kwargs)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def guest(clock):
    from fastapi.testclient import TestClient

    from app.account import get_now
    from app.db import engine
    from app.main import app

    with engine.begin() as c:
        c.execute(text("DELETE FROM users"))
        c.execute(text("DELETE FROM rate_limits"))
    app.dependency_overrides[get_now] = lambda: clock.now
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def api(guest):
    """로그인한 사용자"""
    body = {
        "name": "테스트",
        "email": "test@example.com",
        "username": "tester",
        "password": "test-only-pass",
    }
    assert guest.post("/api/account/signup", json=body).status_code == 201
    return guest
