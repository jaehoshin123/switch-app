import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app import seed
from app.db import engine
from app.models import ContentItem, ContentProgress, SenseProgress, StudyAttempt
from app.scheduler import schedule

CARDS = json.loads((seed.SEEDS / "cards.json").read_text(encoding="utf-8"))
SENSES = json.loads((seed.SEEDS / "senses.json").read_text(encoding="utf-8"))


def ok(response):
    assert response.status_code == 200, response.text
    return response.json()


def read(api, track="sentence"):
    return ok(api.get(f"/api/study/{track}"))


def filters(api, track="sentence", **body):
    return ok(api.patch(f"/api/study/{track}/filters", json=body))


def reveal(api, view, track="sentence", typed=""):
    body = {"cardId": view["card"]["id"], "typed": typed}
    return ok(api.post(f"/api/study/{track}/reveal", json=body))


def go_next(api, view, track="sentence", **extra):
    body = {"cardId": view["card"]["id"], **extra}
    return ok(api.post(f"/api/study/{track}/next", json=body))


def go_previous(api, track="sentence"):
    return ok(api.post(f"/api/study/{track}/previous"))


def answer(api, view, track="sentence", typed="", **extra):
    reveal(api, view, track, typed)
    return go_next(api, view, track, **extra)


def set_current(track, card_id):
    with engine.begin() as c:
        c.execute(
            text("UPDATE study_states SET current_id = :id WHERE track = :track"),
            {"id": card_id, "track": track},
        )


def test_new_serves_each_card_once_and_never_mixes_old_ones(api, clock):
    view, seen = read(api), []
    while view["card"]:
        seen.append(view["card"]["id"])
        view = answer(api, view)
    assert sorted(seen) == sorted(c["id"] for c in CARDS if c["track"] == "sentence")
    clock.forward(days=30)
    view = read(api)
    assert view["card"] is None
    assert view["freshCount"] == 0
    assert view["dueCount"] == len(seen)


@pytest.mark.parametrize("track", ["word", "sentence", "exam", "image"])
def test_answers_are_hidden_until_reveal(api, track):
    if track == "exam":
        filters(api, track, scope="all")
    view = read(api, track)
    card = next(c for c in CARDS if c["id"] == view["card"]["id"])
    assert view["card"]["answer"] is None
    # 필드 이름에도 답과 같은 글자가 있어서(review 속의 view) 값만 본다.
    shown = json.dumps(list(view["card"].values()), ensure_ascii=False)
    assert not any(a in shown for a in card["answers"])
    assert card.get("sense", "-none-") not in shown
    assert reveal(api, view, track)["card"]["answer"]["answers"] == card["answers"]


def test_current_card_and_answer_survive_reload(api):
    shown = reveal(api, read(api), typed="  I tried. ")
    again = read(api)
    assert again["card"] == shown["card"]
    assert again["card"]["answer"]["typed"] == "I tried."


def test_next_needs_reveal_and_the_current_card(api):
    view = read(api)
    body = {"cardId": view["card"]["id"]}
    assert api.post("/api/study/sentence/next", json=body).status_code == 409
    answer(api, view)
    assert api.post("/api/study/sentence/next", json=body).status_code == 409


def test_next_pressed_in_two_windows_is_recorded_once(api):
    view = read(api)
    reveal(api, view)
    body = {"cardId": view["card"]["id"]}
    with ThreadPoolExecutor(5) as pool:
        codes = list(
            pool.map(
                lambda _: api.post("/api/study/sentence/next", json=body).status_code, range(5)
            )
        )
    assert sorted(codes) == [200, 409, 409, 409, 409]
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(StudyAttempt)) == 1


def test_first_requests_at_the_same_time(api):
    read(api, "image")
    with ThreadPoolExecutor(6) as pool:
        views = list(pool.map(lambda _: read(api), range(6)))
    assert len({v["card"]["id"] for v in views}) == 1


def test_similar_expressions_are_not_consecutive(api):
    for _ in range(15):
        api.delete("/api/progress")
        filters(api, "exam", scope="all")
        set_current("exam", "e02")
        assert answer(api, read(api, "exam"), track="exam")["card"]["id"] != "e03"


def test_review_shows_only_due_cards(api, clock):
    first = read(api)
    answer(api, first)
    assert filters(api, mode="review")["card"] is None
    clock.forward(hours=23)
    assert read(api)["card"] is None
    clock.forward(hours=1)
    view = read(api)
    assert (view["card"]["id"], view["dueCount"]) == (first["card"]["id"], 1)


def test_previous_and_next_walk_through_past_cards(api):
    first = read(api)
    assert first["hasPrevious"] is False
    assert go_previous(api)["card"] == first["card"]
    second = answer(api, first, typed="my try")
    third = answer(api, second)
    reveal(api, third, typed="half done")

    view = go_previous(api)
    assert (view["card"]["id"], view["card"]["past"]) == (second["card"]["id"], True)
    assert read(api)["card"] == view["card"]
    view = go_previous(api)
    assert view["card"]["id"] == first["card"]["id"]
    assert view["card"]["answer"]["typed"] == "my try"
    assert view["hasPrevious"] is False
    # 지난 문제에서는 정답 확인이나 힌트를 받지 않는다.
    body = {"cardId": third["card"]["id"]}
    assert api.post("/api/study/sentence/reveal", json=body).status_code == 409
    assert api.post("/api/study/sentence/next", json=body).status_code == 409

    assert go_next(api, view)["card"]["id"] == second["card"]["id"]
    view = go_next(api, second)
    # 풀던 문제로 돌아오고, 오간 것은 푼 횟수에 들어가지 않는다.
    assert (view["card"]["id"], view["card"]["past"]) == (third["card"]["id"], False)
    assert view["card"]["answer"]["typed"] == "half done"
    assert view["today"] == 2
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(StudyAttempt)) == 2


def test_previous_works_after_the_last_card_and_filters_leave_it(api):
    view = filters(api, "image", mode="random")
    while view["card"]:
        last, view = view, answer(api, view, track="image")
    assert view["hasPrevious"] is True
    assert go_previous(api, "image")["card"]["id"] == last["card"]["id"]
    assert go_next(api, last, "image")["card"] is None
    go_previous(api, "image")
    assert filters(api, "image", mode="random")["card"]["past"] is False


def test_schedule():
    now = datetime(2027, 1, 1, tzinfo=UTC)
    days, mastery = [], 0
    for _ in range(5):
        mastery, due = schedule(mastery, now)
        days.append((due - now).days)
    assert days == [1, 3, 7, 14, 14]


def test_mixed_follows_the_ratio(api, clock):
    first = read(api)
    answer(api, first)
    clock.forward(days=1)
    filters(api, reviewRatio=100)
    assert filters(api, mode="mixed")["card"]["id"] == first["card"]["id"]
    filters(api, reviewRatio=0)
    assert filters(api, mode="mixed")["card"]["id"] != first["card"]["id"]


def test_random_does_not_repeat_until_restart(api):
    view, seen = filters(api, "image", mode="random"), []
    while view["card"]:
        seen.append(view["card"]["id"])
        view = answer(api, view, track="image")
    assert len(seen) == len(set(seen)) == 4 == view["seenCount"]
    assert ok(api.post("/api/study/image/restart"))["card"]


def test_filters(api):
    view = filters(api, topic="여행", difficulty=2)
    assert {"s24", "s26"} >= {view["card"]["id"]}
    assert view["freshCount"] == 2
    assert filters(api, topic=None, difficulty=None)["freshCount"] == 30
    # 목표만 바꾸면 지금 문제는 그대로다.
    before = read(api)["card"]["id"]
    changed = filters(api, goal=50)
    assert (changed["card"]["id"], changed["filters"]["goal"]) == (before, 50)
    for bad in ({"goal": 0}, {"mode": "x"}, {"difficulty": 9}, {"userId": 2}):
        assert api.patch("/api/study/sentence/filters", json=bad).status_code == 422


def test_favorites_filter(api):
    assert filters(api, favoritesOnly=True)["card"] is None
    for _ in range(2):
        assert api.put("/api/favorites/cards/s05", json={"on": True}).status_code == 204
    view = read(api)
    assert (view["card"]["id"], view["card"]["favorite"]) == ("s05", True)
    api.put("/api/favorites/cards/s05", json={"on": False})
    assert filters(api, favoritesOnly=True)["card"] is None
    assert api.put("/api/favorites/cards/none", json={"on": True}).status_code == 404


def test_today_counts_a_card_once_and_resets_at_local_midnight(api, clock):
    view = read(api)
    card = view["card"]["id"]
    answer(api, view)
    set_current("sentence", card)
    assert answer(api, read(api))["today"] == 1
    assert read(api, "image")["today"] == 0
    clock.forward(hours=11, minutes=59)
    assert read(api)["today"] == 1
    clock.forward(minutes=1)
    assert read(api)["today"] == 0


def test_typed_answer_is_recorded(api):
    view = answer(api, read(api), typed="Hello")
    assert view["lastTyped"] is True
    assert answer(api, view)["lastTyped"] is False
    with Session(engine) as db:
        typed = db.scalars(select(StudyAttempt.typed_answer).order_by(StudyAttempt.id)).all()
    assert typed == ["Hello", None]


def test_senses_are_learned_separately_and_only_learned_ones_are_examined(api, clock):
    assert read(api, "exam")["card"] is None
    assert api.put("/api/senses/get-over-1/learned").status_code == 204
    learned = [x["id"] for x in ok(api.get("/api/senses")) if x["learned"]]
    assert learned == ["get-over-1"]
    assert read(api, "exam")["card"]["id"] == "e13"
    clock.forward(days=1)
    api.put("/api/senses/get-over-1/learned")
    with Session(engine) as db:
        saved = db.scalars(select(SenseProgress)).one()
        assert saved.learned_at == clock.now - timedelta(days=1)


def test_hint_steps_and_sense_mastery(api):
    def run(hints, used):
        api.delete("/api/progress")
        api.put("/api/senses/get-over-1/learned")
        view = read(api, "exam")
        shown = []
        for _ in range(hints):
            view = ok(api.post("/api/study/exam/hint", json={"cardId": "e13"}))
            shown.append(view["card"]["hint"])
        answer(api, view, track="exam", usedTarget=used)
        with Session(engine) as db:
            return shown, db.scalars(select(SenseProgress)).one().mastery

    assert run(0, True) == ([], 1)
    assert run(0, False) == ([], 0)
    assert run(3, True) == (["g…", "get over", "get over"], 0)


def test_reset_clears_everything(api):
    answer(api, read(api))
    filters(api, goal=5, reviewRatio=80)
    api.put("/api/favorites/senses/pick-up-1", json={"on": True})
    assert api.delete("/api/progress").status_code == 204
    view = read(api)
    assert (view["today"], view["freshCount"]) == (0, 30)
    assert (view["filters"]["goal"], view["filters"]["reviewRatio"]) == (1000, 30)
    assert not any(x["favorite"] for x in ok(api.get("/api/senses")))


def test_seeding_again_adds_nothing_and_keeps_progress(api):
    answer(api, read(api))
    with Session(engine) as db, db.begin():
        db.get_one(ContentItem, "s01").review_status = "approved"
    with Session(engine) as db, db.begin():
        seed.load(db, SENSES, CARDS)
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(ContentItem)) == len(CARDS)
        assert db.scalar(select(func.count()).select_from(ContentProgress)) == 1
        assert db.get_one(ContentItem, "s01").review_status == "approved"


def test_duplicate_sentence_is_rejected():
    copy = {**CARDS[0], "id": "copy", "prompt": "막상 해보니까, 별거 아니더라"}
    assert seed.exact_hash("sentence", copy["prompt"]) == seed.exact_hash(
        "sentence", CARDS[0]["prompt"]
    )
    with Session(engine) as db, pytest.raises(Exception, match="exact_hash"):
        seed.load(db, [], [copy])


def test_sample_content_links(api):
    linked = {c["sense"] for c in CARDS if c["track"] == "exam"}
    assert linked == {x["id"] for x in SENSES}
    for card in CARDS:
        assert len(card["answers"]) >= (1 if card["track"] == "word" else 2)
        if "image" in card:
            file = api.get(f"/api/media/{card['image']['src']}")
            assert file.headers["content-type"].startswith("image/svg+xml")


def test_learned_verbs_are_given_as_a_hint(api):
    read(api, "exam")
    set_current("exam", "e13")
    assert read(api, "exam")["card"]["learnedVerbs"] == []
    for sense in ("pick-up-1", "pick-up-2", "put-off-1", "come-up-1", "run-into-1"):
        api.put(f"/api/senses/{sense}/learned")
    # 목표 구동사를 학습하지 않았으면 헷갈리는 목록을 주지 않는다.
    assert read(api, "exam")["card"]["learnedVerbs"] == []
    api.put("/api/senses/get-over-1/learned")
    verbs = read(api, "exam")["card"]["learnedVerbs"]
    assert len(verbs) == len(set(verbs)) == 4
    assert "get over" in verbs
    assert read(api, "exam")["card"]["learnedVerbs"] == verbs
    assert read(api, "sentence")["card"]["learnedVerbs"] == []
