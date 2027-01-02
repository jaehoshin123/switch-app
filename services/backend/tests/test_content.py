"""seeds/의 실제 콘텐츠 검사. DB에 넣기 전에 잘못된 카드를 찾는다."""

import json
import re
from collections import Counter
from pathlib import Path

from app.phrasal import uses
from app.seed import exact_hash

BACKEND = Path(__file__).parent.parent
CARDS = json.loads((BACKEND / "seeds/cards.json").read_text(encoding="utf-8"))
SENSES = json.loads((BACKEND / "seeds/senses.json").read_text(encoding="utf-8"))
HANGUL = re.compile("[가-힣]")
TRACKS = {"word", "sentence", "exam", "image"}


def repeated(values) -> list:
    return [value for value, count in Counter(values).items() if count > 1]


def test_ids_and_prompts_are_unique():
    assert repeated(c["id"] for c in CARDS) == []
    assert repeated(x["id"] for x in SENSES) == []
    keys = (c["image"]["src"] if "image" in c else c["prompt"] for c in CARDS)
    assert repeated(exact_hash(c["track"], k) for c, k in zip(CARDS, keys, strict=True)) == []
    # 같은 영어 문장을 다른 카드의 정답으로 또 쓰지 않는다.
    sentences = [c for c in CARDS if c["track"] in ("sentence", "exam")]
    assert repeated(exact_hash("", a) for c in sentences for a in c["answers"]) == []


def test_every_card_is_complete():
    for card in CARDS:
        assert card["track"] in TRACKS
        assert card["difficulty"] in (1, 2, 3), card["id"]
        assert card["topic"] and card["pattern"] and card["group"], card["id"]
        assert HANGUL.search(card["prompt"]), card["id"]
        assert len(card["answers"]) >= (1 if card["track"] == "word" else 2), card["id"]
        assert repeated(a.casefold() for a in card["answers"]) == [], card["id"]
        for answer in card["answers"]:
            assert answer == answer.strip() and not HANGUL.search(answer), card["id"]
            if card["track"] != "word":
                assert answer[0].isupper() and answer[-1] in ".?!", (card["id"], answer)


def test_phrasal_verbs_have_examples_and_questions():
    by_sense = Counter(c["sense"] for c in CARDS if c["track"] == "exam")
    assert set(by_sense) == {x["id"] for x in SENSES}
    # 구동사는 뜻마다 복습한다.
    assert all(c["group"] == c["sense"] and c["form"] for c in CARDS if c["track"] == "exam")
    for sense in SENSES:
        assert sense["meaning"] and sense["usage"] and len(sense["examples"]) >= 2, sense["id"]
        for example in sense["examples"]:
            assert HANGUL.search(example["ko"]) and not HANGUL.search(example["en"]), sense["id"]


def test_first_answer_and_examples_use_the_verb():
    verbs = {x["id"]: x["verb"] for x in SENSES}
    for card in CARDS:
        if card["track"] == "exam":
            assert uses(verbs[card["sense"]], card["answers"][0]), card["id"]
    for sense in SENSES:
        for example in sense["examples"]:
            assert uses(sense["verb"], example["en"]), example["en"]


def test_finding_a_phrasal_verb():
    assert uses("pick up", "She picked me up at the station.")
    assert uses("cut down on", "I'm cutting down on coffee.")
    assert not uses("pick up", "Could you come get me at the airport?")
    assert not uses("put off", "Put it on. The light is off.")


def test_images_exist_and_are_described():
    images = [c["image"] for c in CARDS if "image" in c]
    assert len(images) == sum(c["track"] == "image" for c in CARDS)
    for image in images:
        svg = (BACKEND / "media" / image["src"]).read_text(encoding="utf-8")
        assert 'viewBox="0 0 872 630"' in svg and "<script" not in svg
        assert HANGUL.search(image["alt"])
