import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.account import COOKIE, token_hash
from app.db import engine
from app.models import LoginSession, User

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
    body = {"cardId": card, "rating": "good"}
    return api.post("/api/study/sentence/rate", json=body).json()["today"]


def test_reading_the_account_does_not_create_a_user(api):
    assert account(api) == {"profile": None, "answered": 0, "learned": 0}
    assert COOKIE not in api.cookies


def test_signup_keeps_the_records_made_before_it(api):
    solve_one(api)
    api.put("/api/senses/pick-up-1/learned")
    before = api.cookies[COOKIE]
    response = signup(api)
    assert response.status_code == 201
    body = response.json()
    assert (body["answered"], body["learned"]) == (1, 1)
    profile = body["profile"]
    assert (profile["name"], profile["email"], profile["username"]) == (
        "재호",
        "me@example.com",
        "jaeho_1",
    )
    assert "password" not in response.text
    # 가입 전 쿠키는 더 쓸 수 없다.
    assert api.cookies[COOKIE] != before
    with Session(engine) as db:
        assert db.get(LoginSession, token_hash(before)) is None


def test_secrets_are_stored_hashed(api):
    response = signup(api)
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "samesite=lax" in cookie.lower()
    with Session(engine) as db:
        assert db.scalars(select(User.password_hash)).one().startswith("$argon2id$")
        assert db.scalars(select(LoginSession.token_hash)).one() != api.cookies[COOKIE]


def test_records_are_separate_for_each_account(api):
    signup(api)
    assert solve_one(api) == 1
    assert api.post("/api/account/logout").status_code == 204
    assert account(api)["profile"] is None
    assert api.get("/api/study/sentence").json()["today"] == 0

    api.cookies.clear()
    assert signup(api, username="other", email="other@example.com").status_code == 201
    assert api.get("/api/study/sentence").json()["today"] == 0
    api.delete("/api/progress")

    assert login(api, " JAEHO_1 ").status_code == 200
    assert account(api)["answered"] == 1


def test_logged_out_cookie_stops_working(api):
    signup(api)
    old = api.cookies[COOKIE]
    api.post("/api/account/logout")
    api.cookies.set(COOKIE, old)
    assert account(api)["profile"] is None


def test_session_expires(api, clock):
    signup(api)
    clock.forward(days=89)
    assert account(api)["profile"]
    clock.forward(days=1)
    assert account(api)["profile"] is None


def test_wrong_login_looks_the_same_either_way(api):
    signup(api)
    api.cookies.clear()
    wrong, missing = login(api, password="nope nope"), login(api, username="nobody")
    assert wrong.status_code == missing.status_code == 401
    assert wrong.json() == missing.json()
    assert COOKIE not in api.cookies


def test_duplicates(api):
    signup(api)
    assert signup(api).status_code == 409  # 이미 로그인됨
    api.cookies.clear()
    assert "아이디" in signup(api, username="JAEHO_1", email="a@b.co").json()["detail"]
    assert "이메일" in signup(api, username="another").json()["detail"]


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
def test_signup_validation(api, bad):
    assert signup(api, **bad).status_code == 422


def test_account_fields_are_all_or_nothing(api):
    with pytest.raises(Exception, match="ck_users_account"), engine.begin() as c:
        c.execute(text("INSERT INTO users (timezone, username) VALUES ('UTC', 'half')"))
