from datetime import timedelta

import pytest

from app import limits
from app.config import Settings, settings

LOGIN = {"username": "tester", "password": "wrong-password"}


def test_guessing_one_password_is_stopped(api):
    codes = [api.post("/api/account/login", json=LOGIN).status_code for _ in range(21)]
    assert codes == [401] * 20 + [429]
    # 맞는 비밀번호여도 잠깐 막고, 다른 아이디는 막지 않는다.
    right = {**LOGIN, "password": "test-only-pass"}
    assert api.post("/api/account/login", json=right).status_code == 429
    assert api.post("/api/account/login", json={**LOGIN, "username": "other"}).status_code == 401


def test_one_address_is_stopped_only_when_the_server_knows_it(guest, monkeypatch):
    def tries(ip):
        return [
            guest.post(
                "/api/account/login",
                json={**LOGIN, "username": f"user{i}"},
                headers={"x-real-ip": ip},
            ).status_code
            for i in range(31)
        ]

    assert tries("1.1.1.1") == [401] * 31
    monkeypatch.setattr(settings, "client_ip_header", "x-real-ip")
    with limits.engine.begin() as connection:
        connection.exec_driver_sql("DELETE FROM rate_limits")
    assert tries("1.1.1.1") == [401] * 30 + [429]
    response = guest.post("/api/account/login", json=LOGIN, headers={"x-real-ip": "2.2.2.2"})
    assert response.status_code == 401


def test_count_starts_over_after_the_window(guest):
    short = timedelta(microseconds=1)
    assert all(limits.allowed("x", 1, 1, short) for _ in range(3))
    assert limits.allowed("y", 1, 1, timedelta(hours=1))
    assert not limits.allowed("y", 1, 1, timedelta(hours=1))


def test_password_mail_is_refused_without_a_mail_server(guest, monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "")
    response = guest.post("/api/account/password/forgot", json={"email": "a@example.com"})
    assert response.status_code == 400


@pytest.mark.parametrize("prefix", ["postgres://", "postgresql://", "postgresql+psycopg://"])
def test_any_postgres_url_works(prefix):
    assert Settings(database_url=f"{prefix}u:p@h/d").database_url == "postgresql+psycopg://u:p@h/d"
