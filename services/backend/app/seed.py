"""seeds/의 예시 콘텐츠를 넣는다. 여러 번 실행해도 같은 카드가 늘어나지 않는다."""

import hashlib
import json
import re
import unicodedata
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import engine
from app.models import (
    AlternativeAnswer,
    ContentItem,
    ImageAsset,
    PhrasalVerb,
    Sense,
    SenseExample,
    Source,
)

SEEDS = Path(__file__).parent.parent / "seeds"
SOURCE = "switch-sample"


def exact_hash(track: str, text: str) -> str:
    """띄어쓰기, 문장부호, 대소문자만 다른 문장을 같은 것으로 본다."""
    normalized = re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())
    return hashlib.sha256(f"{track}:{normalized}".encode()).hexdigest()


class Table:
    """있던 행을 한 번에 읽어 두고 찾는다. DB가 멀리 있어도 빨리 끝난다."""

    def __init__(self, db: Session, model, key: str, *children):
        self.db, self.model, self.key = db, model, key
        query = select(model).options(*(selectinload(child) for child in children))
        self.rows = {getattr(row, key): row for row in db.scalars(query)}

    def find_or_add(self, value: str):
        row = self.rows.get(value)
        if row is None:
            row = self.rows[value] = self.model(**{self.key: value})
            self.db.add(row)
        return row


def sync_children(rows: list, model, values: list[dict]) -> None:
    """순서 번호를 기준으로 하위 항목을 맞춘다."""
    del rows[len(values) :]
    for i, value in enumerate(values):
        if i == len(rows):
            rows.append(model(position=i))
        for key, v in value.items():
            setattr(rows[i], key, v)


def load(db: Session, senses: list[dict], cards: list[dict]) -> None:
    verbs = Table(db, PhrasalVerb, "lemma")
    images = Table(db, ImageAsset, "storage_key")
    sense_rows = Table(db, Sense, "id", Sense.examples)
    card_rows = Table(db, ContentItem, "id", ContentItem.alternatives)
    source = Table(db, Source, "id").find_or_add(SOURCE)
    source.name = "Switch 예시 콘텐츠"
    source.license = "이 프로젝트에서 직접 작성"
    db.flush()
    for item in senses:
        verbs.find_or_add(item["verb"])
    for item in cards:
        if "image" in item:
            image = images.find_or_add(item["image"]["src"])
            image.alt_text = item["image"]["alt"]
            image.source_id = SOURCE
    # 아래에서 번호로 이어야 하므로 먼저 저장한다.
    db.flush()

    for position, item in enumerate(senses):
        verb = verbs.rows[item["verb"]]
        sense = sense_rows.find_or_add(item["id"])
        sense.phrasal_verb_id = verb.id
        sense.position = position
        sense.meaning = item["meaning"]
        sense.usage_note = item["usage"]
        sense.separable = item["separable"]
        sense.source_id = SOURCE
        examples = [{"english": e["en"], "korean": e["ko"]} for e in item["examples"]]
        sync_children(sense.examples, SenseExample, examples)
    db.flush()

    for item in cards:
        image = images.rows[item["image"]["src"]] if "image" in item else None
        card = card_rows.find_or_add(item["id"])
        card.track = item["track"]
        card.prompt = item["prompt"]
        card.answer, *others = item["answers"]
        card.topic = item["topic"]
        card.difficulty = item["difficulty"]
        card.pattern = item["pattern"]
        card.expression_group = item["group"]
        card.sense_id = item.get("sense")
        card.usage_form = item.get("form")
        card.image_id = image.id if image else None
        # 이미지 문제는 안내문이 모두 같아서 그림으로 구분한다.
        card.exact_hash = exact_hash(item["track"], image.storage_key if image else item["prompt"])
        # 사람이 바꾼 검수 상태는 덮어쓰지 않는다.
        card.review_status = card.review_status or "sample"
        card.source_id = SOURCE
        sync_children(card.alternatives, AlternativeAnswer, [{"answer": a} for a in others])
    db.flush()


def main() -> None:
    senses, cards = (
        json.loads((SEEDS / name).read_text(encoding="utf-8"))
        for name in ("senses.json", "cards.json")
    )
    with Session(engine) as db, db.begin():
        load(db, senses, cards)
    print(f"구동사 의미 {len(senses)}개, 문제 {len(cards)}개를 넣었습니다.")


if __name__ == "__main__":
    main()
