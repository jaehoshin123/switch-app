import re

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_account import ME, account, login, signup

from app import mail
from app.db import engine
from app.models import PasswordReset

NEW = "brand new pass"


@pytest.fixture
def inbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mail, "send", lambda to, subject, body: sent.append((to, body)))
    return sent


def forgot(api, email="ME@example.com "):
    return api.post("/api/account/password/forgot", json={"email": email})


def reset(api, code, password=NEW, email=ME["email"]):
    body = {"email": email, "code": code, "password": password}
    return api.post("/api/account/password/reset", json=body)


def code_in(message):
    return re.search(r"인증번호: (\d{8})\n", message[1])[1]


def other_than(code):
    return f"{(int(code) + 1) % 10**8:08}"


def test_reset_changes_the_password_and_logs_out_everywhere(guest, inbox):
    signup(guest)
    assert forgot(guest).status_code == 204
    [(to, body)] = inbox
    assert to == "me@example.com" and "아이디: jaeho_1" in body
    code = code_in(inbox[0])
    with Session(engine) as db:
        assert db.scalars(select(PasswordReset.code_hash)).one().startswith("$argon2id$")

    assert reset(guest, code).status_code == 204
    assert account(guest)["profile"] is None
    assert login(guest).status_code == 401
    assert login(guest, password=NEW).status_code == 200
    # 인증번호는 한 번만 쓸 수 있다.
    assert reset(guest, code, "another pass").status_code == 400


def test_unknown_email_looks_the_same(guest, inbox):
    signup(guest)
    known, unknown = forgot(guest), forgot(guest, "nobody@example.com")
    assert (known.status_code, known.content) == (unknown.status_code, unknown.content)
    assert len(inbox) == 1
    wrong = reset(guest, other_than(code_in(inbox[0])))
    missing = reset(guest, "00000000", email="nobody@example.com")
    assert wrong.status_code == missing.status_code == 400
    assert wrong.json() == missing.json()


def test_code_stops_working_after_five_wrong_tries(guest, inbox):
    signup(guest)
    forgot(guest)
    code = code_in(inbox[0])
    for _ in range(5):
        assert reset(guest, other_than(code)).status_code == 400
    assert reset(guest, code).status_code == 400
    assert login(guest).status_code == 200


def test_code_expires(guest, inbox, clock):
    signup(guest)
    forgot(guest)
    clock.forward(minutes=10)
    assert reset(guest, code_in(inbox[0])).status_code == 400


def test_new_code_replaces_the_old_one_after_a_minute(guest, inbox, clock):
    signup(guest)
    forgot(guest)
    forgot(guest)
    assert len(inbox) == 1
    clock.forward(minutes=1)
    forgot(guest)
    old, new = map(code_in, inbox)
    if old != new:
        assert reset(guest, old).status_code == 400
    assert reset(guest, new).status_code == 204


@pytest.mark.parametrize("bad", [{"code": "1234"}, {"password": "short"}, {"email": "no-at"}])
def test_reset_validation(guest, bad):
    body = {"email": ME["email"], "code": "12345678", "password": NEW, **bad}
    assert guest.post("/api/account/password/reset", json=body).status_code == 422
