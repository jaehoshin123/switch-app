"""네 가지 연습(영단어, 문장, 활용 시험, 이미지)의 학습 흐름"""

from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import distinct, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import schemas as s
from app.account import CurrentUser, Db, Now
from app.models import (
    ContentItem,
    ContentProgress,
    Favorite,
    PhrasalVerb,
    Rating,
    Sense,
    SenseProgress,
    StudyAttempt,
    StudyState,
    Track,
    User,
)
from app.scheduler import SERVED, advance, filtered, is_due, is_fresh, schedule

router = APIRouter(prefix="/api/study", tags=["study"])

HINT_VERBS = 4
MEDIA_URL = "/api/media"
DEFAULT_GOALS = {Track.word: 100, Track.sentence: 1000, Track.exam: 200, Track.image: 100}


def locked_state(track: Track, db: Db, user: CurrentUser) -> StudyState:
    """같은 탭의 요청을 한 번에 하나씩 처리한다."""
    db.execute(
        insert(StudyState)
        .values(user_id=user.id, track=track, goal=DEFAULT_GOALS[track])
        .on_conflict_do_nothing()
    )
    return db.scalars(
        select(StudyState)
        .where(StudyState.user_id == user.id, StudyState.track == track)
        .with_for_update()
    ).one()


State = Annotated[StudyState, Depends(locked_state)]


def current_card(db: Session, state: StudyState, card_id: str) -> ContentItem:
    if state.current_id != card_id:
        raise HTTPException(409, "지금 문제가 바뀌었습니다.")
    return db.get_one(ContentItem, card_id)


def today_count(db: Session, user: User, track: str, now: datetime) -> int:
    """사용자 시간대 기준 오늘 푼 문제 수. 같은 문제는 한 번만 센다."""
    midnight = now.astimezone(ZoneInfo(user.timezone)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return db.scalar(
        select(func.count(distinct(StudyAttempt.content_id))).where(
            StudyAttempt.user_id == user.id,
            StudyAttempt.track == track,
            StudyAttempt.answered_at >= midnight,
        )
    )


def learned_verbs(db: Session, user: User, card: ContentItem) -> list[str]:
    """학습한 구동사 몇 개. 정답이 섞여 있고, 같은 문제에서는 늘 같은 목록이다."""
    target = card.sense.verb.lemma
    learned = db.scalars(
        select(PhrasalVerb.lemma)
        .join(Sense)
        .join(SenseProgress)
        .where(SenseProgress.user_id == user.id, SenseProgress.learned_at.is_not(None))
        .group_by(PhrasalVerb.lemma)
        .order_by(func.md5(PhrasalVerb.lemma + card.id))
    ).all()
    if target not in learned:
        return []
    others = [verb for verb in learned if verb != target]
    return sorted([target, *others[: HINT_VERBS - 1]])


def card_out(db: Session, user: User, state: StudyState, card: ContentItem) -> s.CardOut:
    verb = card.sense.verb.lemma if card.sense else None
    answer = None
    if state.revealed:
        target = card.sense and s.TargetOut(
            verb=verb, meaning=card.sense.meaning, form=card.usage_form
        )
        answer = s.AnswerOut(
            answers=[card.answer, *(a.answer for a in card.alternatives)],
            typed=state.typed_answer,
            target=target,
        )
    return s.CardOut(
        id=card.id,
        prompt=card.prompt,
        image=card.image
        and s.ImageOut(src=f"{MEDIA_URL}/{card.image.storage_key}", alt=card.image.alt_text),
        favorite=db.get(Favorite, (user.id, card.id)) is not None,
        hint=verb and {0: None, 1: f"{verb[0]}…"}.get(state.hint, verb),
        hint_level=state.hint,
        learned_verbs=learned_verbs(db, user, card) if card.sense else [],
        answer=answer,
    )


def study_out(db: Session, user: User, state: StudyState, now: datetime) -> s.StudyOut:
    db.flush()
    pool = filtered(user, state)

    def count(*conditions) -> int:
        return db.scalar(select(func.count()).select_from(pool.where(*conditions).subquery()))

    served = (ContentItem.track == state.track, ContentItem.review_status.in_(SERVED))

    def options(column) -> list[str]:
        return list(db.scalars(select(column).where(*served).distinct().order_by(column)))

    last_typed = db.scalar(
        select(StudyAttempt.typed_answer)
        .where(StudyAttempt.user_id == user.id, StudyAttempt.track == state.track)
        .order_by(StudyAttempt.id.desc())
        .limit(1)
    )
    card = db.get(ContentItem, state.current_id) if state.current_id else None
    return s.StudyOut(
        card=card and card_out(db, user, state, card),
        filters=s.FiltersOut(
            mode=state.mode,
            scope=state.scope,
            topic=state.topic,
            difficulty=state.difficulty,
            pattern=state.pattern,
            favorites_only=state.favorites_only,
            goal=state.goal,
            review_ratio=user.review_ratio,
        ),
        today=today_count(db, user, state.track, now),
        fresh_count=count(is_fresh(user)),
        due_count=count(is_due(user, now)),
        total=db.scalar(select(func.count()).select_from(ContentItem).where(*served)),
        seen_count=len(state.seen_ids),
        topics=options(ContentItem.topic),
        patterns=options(ContentItem.pattern),
        last_typed=bool(last_typed),
    )


@router.get("/{track}")
def read(db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """지금 문제를 돌려준다. 문제가 없을 때만 새로 고른다."""
    card = db.get(ContentItem, state.current_id) if state.current_id else None
    if card is None or card.review_status not in SERVED:
        advance(db, user, state, now)
    return study_out(db, user, state, now)


@router.patch("/{track}/filters")
def change_filters(
    body: s.FiltersIn, db: Db, user: CurrentUser, state: State, now: Now
) -> s.StudyOut:
    changes = body.model_dump(exclude_unset=True)
    if "review_ratio" in changes:
        user.review_ratio = changes.pop("review_ratio")
    if "goal" in changes:
        state.goal = changes.pop("goal")
    if changes:
        for key, value in changes.items():
            setattr(state, key, value)
        state.seen_ids = []
        db.flush()
        advance(db, user, state, now)
    return study_out(db, user, state, now)


@router.post("/{track}/restart")
def restart(db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """전체 랜덤·즐겨찾기를 처음부터 다시 푼다."""
    state.seen_ids = []
    db.flush()
    advance(db, user, state, now)
    return study_out(db, user, state, now)


@router.post("/{track}/hint")
def hint(body: s.CardIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    card = current_card(db, state, body.card_id)
    if card.sense_id and not state.revealed:
        state.hint = min(state.hint + 1, 2)
    return study_out(db, user, state, now)


@router.post("/{track}/reveal")
def reveal(body: s.RevealIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    current_card(db, state, body.card_id)
    if not state.revealed:
        state.revealed = True
        state.typed_answer = body.typed.strip() or None
    return study_out(db, user, state, now)


@router.post("/{track}/rate")
def rate(body: s.RateIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """자가 평가를 기록하고 다음 문제로 넘어간다."""
    card = current_card(db, state, body.card_id)
    if not state.revealed:
        raise HTTPException(409, "정답을 확인한 뒤에 평가할 수 있습니다.")

    good = body.rating == Rating.good
    progress = db.get(ContentProgress, (user.id, card.id))
    if progress is None:
        progress = ContentProgress(
            user_id=user.id,
            content_id=card.id,
            first_seen_at=now,
            attempt_count=0,
            success_count=0,
            mastery=0,
        )
        db.add(progress)
    progress.last_seen_at = now
    progress.attempt_count += 1
    progress.success_count += good
    progress.mastery, progress.next_review_at = schedule(body.rating, progress.mastery, now)

    db.add(
        StudyAttempt(
            user_id=user.id,
            content_id=card.id,
            track=state.track,
            answered_at=now,
            rating=body.rating,
            hint_used=state.hint > 0,
            used_target=body.used_target if card.sense_id else None,
            typed_answer=state.typed_answer,
        )
    )
    # 문장 숙련도와 별개로, 목표 구동사를 힌트 없이 썼을 때만 의미 숙련도를 올린다.
    if card.sense_id and good and body.used_target and state.hint == 0:
        db.execute(
            insert(SenseProgress)
            .values(user_id=user.id, sense_id=card.sense_id, mastery=1)
            .on_conflict_do_update(
                index_elements=["user_id", "sense_id"],
                set_={"mastery": SenseProgress.mastery + 1},
            )
        )
    state.seen_ids = [*state.seen_ids, card.id]
    db.flush()
    advance(db, user, state, now)
    return study_out(db, user, state, now)
