"""구동사 학습, 즐겨찾기, 기록 초기화"""

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import joinedload, selectinload

from app import schemas as s
from app.account import CurrentUser, Db
from app.models import (
    ContentItem,
    ContentProgress,
    Favorite,
    PhrasalVerb,
    Sense,
    SenseFavorite,
    SenseProgress,
    StudyAttempt,
    StudyState,
)
from app.study import Now

router = APIRouter(prefix="/api", tags=["library"])


@router.get("/senses")
def list_senses(db: Db, user: CurrentUser) -> list[s.SenseOut]:
    """확인된 빈도가 있으면 빈도순, 없으면 등록순"""
    learned = set(
        db.scalars(
            select(SenseProgress.sense_id).where(
                SenseProgress.user_id == user.id, SenseProgress.learned_at.is_not(None)
            )
        )
    )
    favorites = set(
        db.scalars(select(SenseFavorite.sense_id).where(SenseFavorite.user_id == user.id))
    )
    senses = db.scalars(
        select(Sense)
        .join(Sense.verb)
        .options(joinedload(Sense.verb), selectinload(Sense.examples))
        .order_by(PhrasalVerb.frequency_rank.nulls_last(), Sense.position)
    )
    return [
        s.SenseOut(
            id=x.id,
            verb=x.verb.lemma,
            meaning=x.meaning,
            usage=x.usage_note,
            separable=x.separable,
            examples=[s.ExampleOut(en=e.english, ko=e.korean) for e in x.examples],
            learned=x.id in learned,
            favorite=x.id in favorites,
        )
        for x in senses
    ]


@router.put("/senses/{sense_id}/learned", status_code=204)
def complete_sense(sense_id: str, db: Db, user: CurrentUser, now: Now) -> None:
    if db.get(Sense, sense_id) is None:
        raise HTTPException(404)
    statement = insert(SenseProgress).values(user_id=user.id, sense_id=sense_id, learned_at=now)
    db.execute(
        statement.on_conflict_do_update(
            index_elements=["user_id", "sense_id"],
            set_={"learned_at": now},
            where=SenseProgress.learned_at.is_(None),
        )
    )


@router.put("/favorites/senses/{sense_id}", status_code=204)
def favorite_sense(sense_id: str, body: s.FavoriteIn, db: Db, user: CurrentUser) -> None:
    if db.get(Sense, sense_id) is None:
        raise HTTPException(404)
    key = {"user_id": user.id, "sense_id": sense_id}
    if body.on:
        db.execute(insert(SenseFavorite).values(key).on_conflict_do_nothing())
    else:
        db.execute(delete(SenseFavorite).filter_by(**key))


@router.put("/favorites/cards/{card_id}", status_code=204)
def favorite_card(card_id: str, body: s.FavoriteIn, db: Db, user: CurrentUser) -> None:
    if db.get(ContentItem, card_id) is None:
        raise HTTPException(404)
    key = {"user_id": user.id, "content_id": card_id}
    if body.on:
        db.execute(insert(Favorite).values(key).on_conflict_do_nothing())
    else:
        db.execute(delete(Favorite).filter_by(**key))


@router.delete("/progress", status_code=204)
def reset_progress(db: Db, user: CurrentUser) -> None:
    """이 사용자의 학습 기록, 즐겨찾기, 설정을 모두 지운다."""
    for table in (
        StudyState,
        StudyAttempt,
        ContentProgress,
        SenseProgress,
        Favorite,
        SenseFavorite,
    ):
        db.execute(delete(table).where(table.user_id == user.id))
    user.review_ratio = 30
