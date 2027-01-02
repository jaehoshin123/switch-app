import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app import grader, seed
from app.db import engine
from app.models import (
    ContentItem,
    ContentProgress,
    ExpressionProgress,
    SenseProgress,
    StudyAttempt,
    User,
)
from app.scheduler import schedule

TEST_SEEDS = Path(__file__).parent / "seeds"

CARDS = json.loads((TEST_SEEDS / "cards.json").read_text(encoding="utf-8"))
SENSES = json.loads((TEST_SEEDS / "senses.json").read_text(encoding="utf-8"))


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


def right(card_id):
    return next(c["answers"][0] for c in CARDS if c["id"] == card_id)


def answer(api, view, track="sentence", typed=None, **extra):
    """typed를 주지 않으면 맞게 푼다."""
    if typed is None:
        typed = right(view["card"]["id"])
    reveal(api, view, track, typed)
    return go_next(api, view, track, **extra)


def group_of(view):
    """복습은 같은 표현의 다른 문장으로 나올 수 있어 표현으로 비교한다."""
    return next(c["group"] for c in CARDS if c["id"] == view["card"]["id"])


def set_current(track, card_id):
    with engine.begin() as c:
        c.execute(
            text("UPDATE study_states SET current_id = :id WHERE track = :track"),
            {"id": card_id, "track": track},
        )


def test_new_serves_each_card_once_and_never_mixes_old_ones(api, clock):
    view, seen = filters(api, mode="new"), []
    while view["card"]:
        seen.append(view["card"]["id"])
        view = answer(api, view)
    assert sorted(seen) == sorted(c["id"] for c in CARDS if c["track"] == "sentence")
    clock.forward(days=30)
    view = read(api)
    assert view["card"] is None
    assert view["freshCount"] == 0
    # 복습은 표현마다 한 번이다.
    assert view["dueCount"] == len({c["group"] for c in CARDS if c["track"] == "sentence"})


@pytest.mark.parametrize("track", ["word", "sentence", "exam", "image"])
def test_answers_are_hidden_until_reveal(api, track):
    if track == "exam":
        api.put("/api/senses/put-off-1/learned")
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


def test_review_shows_only_due_cards(api, clock):
    first = read(api)
    answer(api, first)
    assert filters(api, mode="review")["card"] is None
    # 몇 시에 풀었든 다음 날이 되면 나온다.
    clock.forward(hours=11, minutes=59)
    assert read(api)["card"] is None
    clock.forward(minutes=1)
    view = read(api)
    assert (group_of(view), view["dueCount"]) == (group_of(first), 1)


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
    user = User(timezone="Asia/Seoul")
    now = datetime(2027, 1, 1, 20, tzinfo=ZoneInfo("Asia/Seoul"))

    def after(stage, **result):
        stage, due = schedule(user, stage, now, **{"again": False, "hint": False, **result})
        return stage, due - datetime(2027, 1, 1, tzinfo=ZoneInfo("Asia/Seoul"))

    days = [after(stage)[1].days for stage in range(7)]
    assert days == [1, 3, 7, 14, 30, 60, 60]
    assert after(0, hint=True) == (1, timedelta(days=1))
    assert after(3, hint=True) == (3, timedelta(days=7))
    assert after(5, again=True) == (1, timedelta(days=1))


def test_mixed_follows_the_ratio(api, clock):
    first = read(api)
    answer(api, first)
    clock.forward(days=1)
    filters(api, reviewRatio=100)
    assert group_of(filters(api, mode="mixed")) == group_of(first)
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
    assert answer(api, view, typed="")["lastTyped"] is False
    with Session(engine) as db:
        typed = db.scalars(select(StudyAttempt.typed_answer).order_by(StudyAttempt.id)).all()
    assert typed == ["Hello", None]


def test_senses_are_learned_separately(api, clock):
    assert read(api, "exam")["card"] is None
    assert api.put("/api/senses/get-over-1/learned").status_code == 204
    learned = [x["id"] for x in ok(api.get("/api/senses")) if x["learned"]]
    assert learned == ["get-over-1"]
    clock.forward(days=1)
    api.put("/api/senses/get-over-1/learned")
    with Session(engine) as db:
        saved = db.scalars(select(SenseProgress)).one()
        assert saved.learned_at == clock.now - timedelta(days=1)


def test_hint_steps_and_sense_mastery(api):
    def run(hints, again=False):
        api.delete("/api/progress")
        api.put("/api/senses/get-over-1/learned")
        view = read(api, "exam")
        shown = []
        for _ in range(hints):
            view = ok(api.post("/api/study/exam/hint", json={"cardId": view["card"]["id"]}))
            shown.append(view["card"]["hint"])
        if again:
            reveal(api, view, "exam")
            ok(api.post("/api/study/exam/retry", json={"cardId": view["card"]["id"]}))
        answer(api, view, track="exam")
        with Session(engine) as db:
            return shown, db.scalars(select(SenseProgress)).one().mastery

    assert run(0) == ([], 1)
    assert run(0, again=True) == ([], 0)
    assert run(3) == (["g…", "get over", "get over"], 0)


def test_answers_tell_which_sentences_use_the_verb(api):
    api.put("/api/senses/put-off-1/learned")
    read(api, "exam")
    set_current("exam", "e01")
    target = reveal(api, read(api, "exam"), "exam")["card"]["answer"]["target"]
    assert target["used"] == [True, False]


def test_reset_clears_everything(api):
    answer(api, read(api))
    filters(api, goal=5, reviewRatio=80)
    api.put("/api/favorites/senses/pick-up-1", json={"on": True})
    assert api.delete("/api/progress").status_code == 204
    view = read(api)
    assert (view["today"], view["freshCount"]) == (0, 30)
    assert (view["filters"]["goal"], view["filters"]["reviewRatio"]) == (7, 30)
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


def test_learned_verbs_are_given_as_a_hint(api):
    api.put("/api/senses/get-over-1/learned")
    assert read(api, "exam")["card"]["learnedVerbs"] == ["get over"]
    for sense in ("pick-up-1", "pick-up-2", "put-off-1", "come-up-1", "run-into-1"):
        api.put(f"/api/senses/{sense}/learned")
    verbs = read(api, "exam")["card"]["learnedVerbs"]
    assert len(verbs) == len(set(verbs)) == 4
    assert "get over" in verbs
    assert read(api, "exam")["card"]["learnedVerbs"] == verbs
    assert read(api, "sentence")["card"]["learnedVerbs"] == []


def learn(api, view):
    return ok(api.post("/api/study/exam/learned", json={"senseId": view["sense"]["id"]}))


def expression(group):
    with Session(engine) as db:
        query = select(ExpressionProgress).where(ExpressionProgress.expression_group == group)
        return db.scalars(query).one()


def test_auto_never_ends_and_starts_with_what_is_due(api, clock):
    view, seen = read(api, "image"), []
    for _ in range(4):
        seen.append(view["card"]["seen"])
        view = answer(api, view, track="image")
    assert seen == [False] * 4
    for _ in range(10):
        assert view["card"]["seen"]
        before, view = view, answer(api, view, track="image")
        assert view["card"]["id"] != before["card"]["id"]
    # 미리 푼 것으로는 간격이 늘지 않는다.
    with Session(engine) as db:
        assert set(db.scalars(select(ExpressionProgress.stage))) == {1}

    first = read(api)
    answer(api, first)
    clock.forward(days=1)
    set_current("sentence", None)
    view = read(api)
    assert group_of(view) == group_of(first)


def test_retry_goes_back_to_the_same_card(api, clock):
    set_stage = text("UPDATE user_expression_progress SET stage = 4, next_review_at = now()")
    first = read(api, "word")
    body = {"cardId": first["card"]["id"]}
    # 정답을 보기 전에는 할 일이 없다.
    assert ok(api.post("/api/study/word/retry", json=body))["card"] == first["card"]
    reveal(api, first, "word", typed="wrong")
    assert ok(api.post("/api/study/word/retry", json=body))["card"] == first["card"]
    assert read(api, "word")["today"] == 0
    assert api.post("/api/study/word/next", json=body).status_code == 409

    # 다시 풀어 맞혀도 처음 쓴 답으로 기록한다.
    view = answer(api, first, "word")
    assert view["today"] == 1
    assert view["card"]["id"] != first["card"]["id"]
    assert answer(api, view, "word")["today"] == 2
    with Session(engine) as db:
        attempts = db.scalars(select(StudyAttempt).order_by(StudyAttempt.id)).all()
        assert [(x.rating, x.typed_answer) for x in attempts] == [
            ("again", "wrong"),
            ("good", right(view["card"]["id"])),
        ]

    # 간격이 길던 표현도 내일부터 다시 복습한다.
    with engine.begin() as c:
        c.execute(set_stage)
    set_current("word", body["cardId"])
    reveal(api, first, "word")
    api.post("/api/study/word/retry", json=body)
    answer(api, first, "word")
    assert expression(group_of(first)).stage == 1


def sense_of(view):
    return next(c["sense"] for c in CARDS if c["id"] == view["card"]["id"])


def test_review_uses_another_sentence_of_the_same_expression(api, clock):
    api.put("/api/senses/pick-up-1/learned")
    read(api, "exam")
    set_current("exam", "e02")
    answer(api, read(api, "exam"), track="exam")
    clock.forward(days=1)
    # 복습은 카드를 먼저 다시 보고 시험에서 다른 문장으로 푼다.
    view = filters(api, "exam", scope="review")
    assert (view["sense"]["id"], view["sense"]["learned"], view["card"]) == (
        "pick-up-1",
        True,
        None,
    )
    view = learn(api, view)
    assert (view["sense"], view["card"]["id"]) == (None, "e03")
    answer(api, view, track="exam")
    assert expression("pick-up-1").stage == 2


def test_cards_and_exam_are_separate(api, clock):
    ids = [x["id"] for x in SENSES]
    view = read(api, "exam")
    assert (view["card"], view["exam"]) == (None, {"done": 0, "total": 0})
    for i in range(4):
        assert view["sense"]["id"] == ids[i]
        clock.forward(minutes=1)
        view = learn(api, view)
    assert (view["today"], view["exam"]) == (4, {"done": 0, "total": 4})

    # 한 문제를 풀고 나가도 카드와 시험이 서로 바뀌지 않고 그대로 이어진다.
    asked = [sense_of(view)]
    view = answer(api, view, track="exam")
    assert (view["exam"], view["sense"]["id"]) == ({"done": 1, "total": 4}, ids[4])
    question = view["card"]["id"]
    reveal(api, view, "exam")
    view = learn(api, read(api, "exam"))
    assert (view["card"]["id"], view["card"]["answer"] is None) == (question, False)
    assert view["exam"] == {"done": 1, "total": 5}

    # 못 푼 것은 다음 날에도 시험에 남고, 카드로 다시 나오지 않는다.
    clock.forward(days=1)
    view = read(api, "exam")
    assert (view["card"]["id"], view["exam"]) == (question, {"done": 0, "total": 4})
    assert view["hasPrevious"] is False
    while view["card"]:
        clock.forward(minutes=1)
        asked.append(sense_of(view))
        view = answer(api, view, track="exam")
    assert sorted(asked) == sorted(ids[:5])
    assert view["exam"] == {"done": 4, "total": 4}
    assert view["hasPrevious"] is True
    assert go_previous(api, "exam")["card"]["past"]


def test_today_cards_leave_out_what_only_needs_the_exam(api, clock):
    filters(api, "exam", goal=3)
    view = read(api, "exam")
    assert (view["today"], view["target"]) == (0, 3)
    for _ in range(3):
        view = learn(api, view)
    answer(api, view, track="exam")
    clock.forward(days=1)
    view = read(api, "exam")
    # 복습 1 + 새 구동사 3. 시험만 남은 2개는 시험에서 푼다.
    assert (view["today"], view["target"], view["exam"]["total"]) == (0, 4, 2)
    # 어제 보던 새 카드를 넘기면 복습할 카드부터 나온다.
    assert not view["sense"]["learned"]
    assert learn(api, view)["sense"]["learned"]


def test_previous_walks_through_todays_phrasal_verbs(api, clock):
    def previous():
        return ok(api.post("/api/study/exam/previous-sense"))

    ids = [x["id"] for x in SENSES]
    view = read(api, "exam")
    assert view["hasPreviousSense"] is False
    for _ in range(3):
        clock.forward(minutes=1)
        view = learn(api, view)
    assert [previous()["sense"]["id"] for _ in range(4)] == [ids[2], ids[1], ids[0], ids[0]]
    view = read(api, "exam")
    assert view["hasPreviousSense"] is False
    for i in (1, 2, 3):
        view = learn(api, view)
        assert view["sense"]["id"] == ids[i]
    assert (view["today"], view["exam"]["total"]) == (3, 3)


def test_favorite_phrasal_verbs_can_be_repeated(api):
    api.put("/api/favorites/senses/get-over-1", json={"on": True})
    view = filters(api, "exam", scope="favorite")
    assert view["sense"]["id"] == "get-over-1"
    view = learn(api, view)
    assert (view["sense"], view["seenCount"]) == (None, 1)
    assert ok(api.post("/api/study/exam/restart"))["sense"]["id"] == "get-over-1"


def test_showing_a_chosen_phrasal_verb_keeps_the_question(api):
    view = learn(api, read(api, "exam"))
    question = view["card"]
    view = ok(api.post("/api/study/exam/sense", json={"senseId": "get-over-1"}))
    assert (view["card"], view["sense"]["verb"]) == (question, "get over")
    assert learn(api, view)["card"]["id"] == question["id"]
    body = {"senseId": "get-over-1"}
    assert api.post("/api/study/exam/learned", json=body).status_code == 409
    assert api.post("/api/study/exam/sense", json={"senseId": "x"}).status_code == 404


def plan(api, track="sentence"):
    row = next(x for x in ok(api.get("/api/home"))["today"] if x["track"] == track)
    return row["done"], row["target"], row["reviews"], row["carried"]


def test_unfinished_new_cards_move_to_the_next_day(api, clock):
    filters(api, goal=3)
    assert plan(api) == (0, 3, 0, 0)
    answer(api, read(api))
    assert plan(api) == (1, 3, 0, 0)
    clock.forward(days=1)
    # 새 문제 3 + 어제 못 한 2 + 어제 푼 것 복습 1
    assert plan(api) == (0, 6, 1, 2)
    view = read(api)
    assert (view["target"], view["reviews"], view["carried"]) == (6, 1, 2)
    # 오래 쉬어도 하루치까지만 넘어온다.
    clock.forward(days=20)
    assert plan(api) == (0, 7, 1, 3)
    assert filters(api, goal=10)["target"] == 14


def test_plan_never_asks_for_more_than_there_is(api):
    assert filters(api, "image", goal=50)["target"] == 4


def test_home_calendar(api, clock):
    for track, goal in {"word": 4, "sentence": 3, "exam": 2, "image": 1}.items():
        filters(api, track, goal=goal)
    view = read(api)
    for _ in range(5):
        view = answer(api, view)
    clock.forward(days=1)
    answer(api, read(api, "word"), track="word")
    home = ok(api.get("/api/home"))
    assert home["day"] == "2027-01-06"
    # 목표보다 더 푼 것은 다른 탭을 한 것으로 치지 않는다.
    assert home["days"][0] == {"date": "2027-01-05", "solved": 5, "done": 3, "target": 10}
    assert (home["days"][1]["solved"], home["days"][1]["done"]) == (1, 1)
    assert ok(api.get("/api/home?month=2026-12"))["days"] == []
    assert api.get("/api/home?month=2027-13").status_code == 422


def result(api, track="word"):
    return ok(api.get(f"/api/home/{track}"))


def test_today_result_lists_mistakes(api, clock):
    def solve(card_id, track="word", **kwargs):
        set_current(track, card_id)
        answer(api, read(api, track), track, **kwargs)

    filters(api, "word", mode="random")
    assert result(api) == {"done": 0, "target": 40, "correct": 0, "mistakes": []}
    solve("w01", typed="Put  off")
    solve("w02", typed="")
    solve("w03", typed="")
    # 나중에 맞혀도 그날 처음 푼 결과를 쓴다.
    solve("w03")
    now = result(api)
    assert (now["done"], now["correct"]) == (3, 1)
    assert [(x["id"], x["typed"], x["note"]) for x in now["mistakes"]] == [
        ("w02", None, grader.BLANK),
        ("w03", None, grader.BLANK),
    ]
    # 채점이 없던 때의 기록은 정답률에 넣지 않는다.
    with engine.begin() as c:
        c.execute(text("UPDATE study_attempts SET correct = NULL WHERE content_id = 'w01'"))
    assert (result(api)["done"], result(api)["correct"]) == (3, 0)

    read(api, "image")
    solve("i01", track="image", typed="")
    assert [x["id"] for x in result(api, "image")["mistakes"]] == ["i01"]
    clock.forward(days=1)
    assert result(api)["done"] == 0


def test_ai_grades_only_what_differs_from_the_answers(api, monkeypatch):
    asked = []

    def ask(question):
        learner = question["learner"]
        asked.append((question["kind"], learner))
        return grader.Verdict(
            correct=learner == "Another way.", corrected="I am on time.", note="in → on"
        )

    monkeypatch.setattr(grader, "ask_ai", ask)
    first = read(api)
    shown = reveal(api, first, typed="I am in time.")["card"]["answer"]
    assert (shown["correct"], shown["corrected"], shown["note"]) == (
        False,
        "I am on time.",
        "in → on",
    )
    # 틀린 것은 내일 다시 복습한다.
    view = go_next(api, first)
    assert result(api, "sentence")["mistakes"][0]["corrected"] == "I am on time."
    assert expression(group_of(first)).stage == 1

    shown = reveal(api, view, typed="Another way.")["card"]["answer"]
    assert (shown["correct"], shown["corrected"]) == (True, None)
    view = go_next(api, view)
    assert asked == [("sentence", "I am in time."), ("sentence", "Another way.")]
    view = answer(api, view)
    assert reveal(api, view)["card"]["answer"]["correct"] is False
    assert len(asked) == 2


def test_answer_that_cannot_be_graded_is_left_out(api, monkeypatch):
    first = read(api, "image")
    body = {"cardId": first["card"]["id"]}
    shown = reveal(api, first, "image", typed="Something else.")["card"]["answer"]
    assert shown["correct"] is None
    # 다시 써서 채점되면 그 결과를 쓴다.
    ok(api.post("/api/study/image/retry", json=body))
    view = answer(api, first, "image")
    assert result(api, "image")["correct"] == 1

    answer(api, view, "image", typed="Something else.")
    now = result(api, "image")
    assert (now["done"], now["correct"], now["mistakes"]) == (2, 1, [])
    # 맞았는지 모르니 내일 다시 낸다.
    assert expression(group_of(view)).stage == 1


def test_ai_gets_what_it_needs_for_each_track(api, monkeypatch):
    asked = []
    monkeypatch.setattr(grader, "ask_ai", asked.append)
    api.put("/api/senses/pick-up-1/learned")
    for track in ("word", "exam", "image"):
        reveal(api, read(api, track), track, typed="my answer")
    word, exam, image = asked
    assert set(word) == {"kind", "korean", "accepted", "learner"}
    assert exam["phrasal_verb"].startswith("pick up: ")
    assert image["scene"]
