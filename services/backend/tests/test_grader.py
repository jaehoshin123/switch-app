"""AI 채점 요청과 응답 모양. 진짜 API는 부르지 않는다."""

import json

import anthropic
import httpx2
import pytest

from app import grader
from app.models import ContentItem


@pytest.fixture
def ai(monkeypatch):
    """정해 둔 응답을 돌려주고 받은 요청을 모은다."""
    sent, reply = [], {"status": 200, "stop_reason": "end_turn", "text": ""}

    def handle(request):
        sent.append(json.loads(request.content))
        if reply["status"] != 200:
            error = {"type": "error", "error": {"type": "api_error", "message": "x"}}
            return httpx2.Response(reply["status"], json=error)
        message = {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "test",
            "content": [
                {"type": "thinking", "thinking": "", "signature": "x"},
                {"type": "text", "text": reply["text"]},
            ],
            "stop_reason": reply["stop_reason"],
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }
        return httpx2.Response(200, json=message)

    http = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handle))
    fake = anthropic.Anthropic(api_key="test", http_client=http, max_retries=0)
    monkeypatch.setattr(grader, "client", lambda: fake)
    monkeypatch.setattr(grader.settings, "anthropic_api_key", "test")
    return sent, reply


def grade(typed):
    card = ContentItem(track="sentence", prompt="월요일에 만나자.", answer="Let's meet on Monday.")
    return grader.grade(card, typed)


def test_asks_once_and_reads_the_verdict(ai):
    sent, reply = ai
    verdict = {"correct": False, "corrected": "Let's meet on Monday.", "note": "in → on"}
    reply["text"] = json.dumps(verdict)
    assert grade("Let's meet in Monday.").model_dump() == verdict
    [request] = sent
    assert request["output_config"]["effort"] == "low"
    assert request["output_config"]["format"]["type"] == "json_schema"
    assert json.loads(request["messages"][0]["content"])["learner"] == "Let's meet in Monday."


def test_blank_and_exact_answers_are_free(ai):
    sent, _ = ai
    assert grade(None).correct is False
    assert grade("let’s meet on monday").correct is True
    assert sent == []


@pytest.mark.parametrize(
    "change",
    [{"status": 401}, {"status": 529}, {"stop_reason": "refusal"}, {"text": '{"correct": tr'}],
)
def test_failure_leaves_it_ungraded(ai, change):
    ai[1].update({"text": '{"correct": true, "corrected": "", "note": ""}', **change})
    assert grade("See you Monday.") is None


def test_word_falls_back_to_spelling(ai):
    ai[1]["status"] = 500
    card = ContentItem(track="word", prompt="미루다", answer="postpone")
    assert grader.grade(card, "postpon").note == grader.SPELLING_ONLY


def test_no_key_means_no_call(ai, monkeypatch):
    monkeypatch.setattr(grader.settings, "anthropic_api_key", "")
    assert grade("See you Monday.") is None
    assert ai[0] == []
