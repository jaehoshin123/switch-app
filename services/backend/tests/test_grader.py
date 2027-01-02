"""AI 채점 요청과 응답 모양. 진짜 API는 부르지 않는다."""

import json

import httpx
import pytest
from sqlalchemy import text

from app import grader
from app.db import engine
from app.models import ContentItem

OK = '{"correct": true, "corrected": "", "note": ""}'


@pytest.fixture
def ai(monkeypatch):
    """정해 둔 응답을 돌려주고 받은 요청을 모은다."""
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM rate_limits"))
    sent, reply = [], {"status": {}, "text": OK}

    def handle(request):
        assert request.headers["authorization"] == "Bearer test"
        sent.append(json.loads(request.content))
        status = reply["status"].get(sent[-1]["model"], 200)
        return httpx.Response(status, json={"choices": [{"message": {"content": reply["text"]}}]})

    transport = httpx.MockTransport(handle)
    monkeypatch.setattr(grader, "client", lambda: httpx.Client(transport=transport))
    monkeypatch.setattr(grader.settings, "llm_api_key", "test")
    monkeypatch.setattr(grader.settings, "llm_models", "big,small")
    return sent, reply


def grade(typed):
    card = ContentItem(track="sentence", prompt="월요일에 만나자.", answer="Let's meet on Monday.")
    return grader.grade(card, typed, user_id=1)


def test_asks_once_and_reads_the_verdict(ai):
    sent, reply = ai
    verdict = {"correct": False, "corrected": "Let's meet on Monday.", "note": "in → on"}
    reply["text"] = json.dumps(verdict)
    assert grade("Let's meet in Monday.").model_dump() == verdict
    [request] = sent
    schema = request["response_format"]["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    assert schema["required"] == ["correct", "corrected", "note"]
    assert json.loads(request["messages"][1]["content"])["learner"] == "Let's meet in Monday."


def test_blank_and_exact_answers_are_free(ai):
    sent, _ = ai
    assert grade(None).correct is False
    assert grade("let’s meet on monday").correct is True
    assert sent == []


@pytest.mark.parametrize(
    "change",
    [
        {"status": {"big": 401}},
        {"status": {"big": 429, "small": 503}},
        {"text": '{"correct": tr'},
        {"text": None},
    ],
)
def test_failure_leaves_it_ungraded(ai, change):
    ai[1].update(change)
    assert grade("See you Monday.") is None


@pytest.mark.parametrize("status", [429, 503])
def test_next_model_is_used_when_the_first_is_unavailable(ai, status):
    sent, reply = ai
    reply["status"] = {"big": status}
    assert grade("See you Monday.").correct is True
    assert [request["model"] for request in sent] == ["big", "small"]


def test_word_falls_back_to_spelling(ai):
    ai[1]["status"] = {"big": 500}
    card = ContentItem(track="word", prompt="미루다", answer="postpone")
    assert grader.grade(card, "postpon", user_id=1).note == grader.SPELLING_ONLY


def test_no_key_means_no_call(ai, monkeypatch):
    monkeypatch.setattr(grader.settings, "llm_api_key", "")
    assert grade("See you Monday.") is None
    assert ai[0] == []


@pytest.mark.parametrize("name", ["ai_daily_per_user", "ai_daily_total"])
def test_daily_limit_stops_the_calls(ai, monkeypatch, name):
    monkeypatch.setattr(grader.settings, name, 2)
    assert [grade("See you Monday.") is None for _ in range(3)] == [False, False, True]
    assert len(ai[0]) == 2
