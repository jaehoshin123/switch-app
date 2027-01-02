from datetime import timedelta

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.account import COOKIE, token_hash
from app.db import engine
from app.models import LoginSession, SenseProgress, User

ME = {
    "name": " 재호 ",
    "email": "Me@Example.com",
    "username": "Jaeho_1",
    "password": "correct horse",
}


def signup(api, **changes):
    return api.post("/api/account/signup", json={**ME, **changes})


def login(api, username="jaeho_1", password=ME["password"]):
    return api.post("/api/account/login", json={"username": username, "password": password})


def account(api):
    return api.get("/api/account").json()


def solve_one(api):
    card = api.get("/api/study/sentence").json()["card"]["id"]
    api.post("/api/study/sentence/reveal", json={"cardId": card})
    return api.post("/api/study/sentence/next", json={"cardId": card}).json()["today"]


def test_reading_the_account_does_not_create_a_user(guest):
    assert account(guest) == {"profile": None, "answered": 0, "learned": 0}
    assert COOKIE not in guest.cookies


def test_studying_needs_an_account(guest):
    for path in ("/api/home", "/api/senses", "/api/study/word"):
        assert guest.get(path).status_code == 401
    assert COOKIE not in guest.cookies


def test_signup_keeps_the_records_made_without_an_account(guest, clock):
    """전에 로그인 없이 쓰던 사람이 가입하면 기록이 이어진다."""
    with Session(engine) as db, db.begin():
        user = User(timezone="Asia/Seoul")
        db.add(user)
        db.flush()
        expires = clock.now + timedelta(days=1)
        db.add(LoginSession(token_hash=token_hash("old"), user_id=user.id, expires_at=expires))
        db.add(SenseProgress(user_id=user.id, sense_id="pick-up-1", learned_at=clock.now))
    guest.cookies.set(COOKIE, "old")
    assert guest.get("/api/home").status_code == 401
    response = signup(guest)
    assert response.status_code == 201
    assert response.json()["learned"] == 1
    profile = response.json()["profile"]
    assert (profile["name"], profile["email"], profile["username"]) == (
        "재호",
        "me@example.com",
        "jaeho_1",
    )
    assert "password" not in response.text
    # 가입 전 쿠키는 더 쓸 수 없다.
    with Session(engine) as db:
        assert db.get(LoginSession, token_hash("old")) is None


def test_secrets_are_stored_hashed(guest):
    response = signup(guest)
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "samesite=lax" in cookie.lower()
    with Session(engine) as db:
        assert db.scalars(select(User.password_hash)).one().startswith("$argon2id$")
        assert db.scalars(select(LoginSession.token_hash)).one() != guest.cookies[COOKIE]


def test_records_are_separate_for_each_account(guest):
    signup(guest)
    assert solve_one(guest) == 1
    assert guest.post("/api/account/logout").status_code == 204
    assert account(guest)["profile"] is None
    assert guest.get("/api/study/sentence").status_code == 401

    assert signup(guest, username="other", email="other@example.com").status_code == 201
    assert guest.get("/api/study/sentence").json()["today"] == 0
    guest.delete("/api/progress")

    assert login(guest, " JAEHO_1 ").status_code == 200
    assert account(guest)["answered"] == 1


def test_logged_out_cookie_stops_working(guest):
    signup(guest)
    old = guest.cookies[COOKIE]
    guest.post("/api/account/logout")
    guest.cookies.set(COOKIE, old)
    assert account(guest)["profile"] is None


def test_session_expires(guest, clock):
    signup(guest)
    clock.forward(days=89)
    assert account(guest)["profile"]
    clock.forward(days=1)
    assert account(guest)["profile"] is None


def test_wrong_login_looks_the_same_either_way(guest):
    signup(guest)
    guest.cookies.clear()
    wrong, missing = login(guest, password="nope nope"), login(guest, username="nobody")
    assert wrong.status_code == missing.status_code == 401
    assert wrong.json() == missing.json()
    assert COOKIE not in guest.cookies


def test_duplicates(guest):
    signup(guest)
    assert signup(guest).status_code == 409  # 이미 로그인됨
    guest.cookies.clear()
    assert "아이디" in signup(guest, username="JAEHO_1", email="a@b.co").json()["detail"]
    assert "이메일" in signup(guest, username="another").json()["detail"]


@pytest.mark.parametrize(
    "bad",
    [
        {"name": "  "},
        {"email": "no-at"},
        {"username": "abc"},
        {"username": "한글아이디"},
        {"password": "short"},
    ],
)
def test_signup_validation(guest, bad):
    assert signup(guest, **bad).status_code == 422


def test_account_fields_are_all_or_nothing(guest):
    with pytest.raises(Exception, match="ck_users_account"), engine.begin() as c:
        c.execute(text("INSERT INTO users (timezone, username) VALUES ('UTC', 'half')"))
