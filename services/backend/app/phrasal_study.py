"""구동사 학습 카드와 시험

학습 카드는 복습할 구동사와 새 구동사를 보여 준다. 시험은 학습했지만 아직 문제를 풀지
않은 구동사를 하나씩 묻는다. 풀 때마다 기록되므로 언제 나가도 남은 것부터 이어진다.
"""

from datetime import datetime

from sqlalchemy import Select, exists, func, or_, select, tuple_
from sqlalchemy.orm import Session

from app.models import (
    ContentItem,
    ContentProgress,
    Favorite,
    PhrasalVerb,
    Scope,
    Sense,
    SenseFavorite,
    SenseProgress,
    StudyAttempt,
    StudyState,
    Track,
    User,
)
from app.scheduler import SERVED, filtered, is_due, local_day, local_midnight


def _today(user: User, now: datetime) -> datetime:
    return local_midnight(user, local_day(user, now))


def waiting(user: User, before: datetime | None = None) -> Select[tuple[str]]:
    """시험을 기다리는 구동사. before를 주면 그때 기다리고 있던 것"""
    tested = (
        exists()
        .where(
            StudyAttempt.user_id == user.id,
            StudyAttempt.content_id == ContentItem.id,
            ContentItem.sense_id == SenseProgress.sense_id,
            StudyAttempt.answered_at >= SenseProgress.studied_at,
        )
        .correlate(SenseProgress)
    )
    askable = (
        exists()
        .where(
            ContentItem.sense_id == SenseProgress.sense_id, ContentItem.review_status.in_(SERVED)
        )
        .correlate(SenseProgress)
    )
    query = select(SenseProgress.sense_id).where(
        SenseProgress.user_id == user.id, SenseProgress.studied_at.is_not(None), askable
    )
    if before is None:
        return query.where(~tested)
    return query.where(
        SenseProgress.studied_at < before, ~tested.where(StudyAttempt.answered_at < before)
    )


def size(db: Session, query: Select) -> int:
    return db.scalar(select(func.count()).select_from(query.subquery()))


def exam_progress(db: Session, user: User, now: datetime) -> tuple[int, int]:
    """(오늘 푼 구동사 수, 남은 것까지 더한 수)"""
    left = waiting(user)
    done = (
        select(ContentItem.sense_id)
        .join(StudyAttempt)
        .where(
            StudyAttempt.user_id == user.id,
            StudyAttempt.track == Track.exam,
            StudyAttempt.answered_at >= _today(user, now),
            ContentItem.sense_id.not_in(left),
        )
        .distinct()
    )
    count = size(db, done)
    return count, count + size(db, left)


def pick_question(db: Session, user: User) -> ContentItem | None:
    """시험을 기다리는 구동사 하나를 골라, 안 본 문장부터 낸다."""
    sense_id = db.scalar(waiting(user).order_by(func.random()).limit(1))
    if sense_id is None:
        return None
    return db.scalar(
        select(ContentItem)
        .outerjoin(
            ContentProgress,
            (ContentProgress.content_id == ContentItem.id) & (ContentProgress.user_id == user.id),
        )
        .where(ContentItem.sense_id == sense_id, ContentItem.review_status.in_(SERVED))
        .order_by(ContentProgress.last_seen_at.nulls_first(), func.random())
        .limit(1)
    )


def is_waiting(db: Session, user: User, card: ContentItem) -> bool:
    query = waiting(user).where(SenseProgress.sense_id == card.sense_id)
    return card.review_status in SERVED and db.scalar(query) is not None


def studied_today(user: User, now: datetime):
    return (
        select(SenseProgress)
        .join(Sense)
        .where(SenseProgress.user_id == user.id, SenseProgress.studied_at >= _today(user, now))
    )


def today_cards(db: Session, user: User, now: datetime, planned: int) -> tuple[int, int]:
    """(오늘 본 카드 수, 오늘 볼 카드 수). 전에 보고 시험만 남은 것은 카드로 다시 보지 않는다."""
    done = size(db, studied_today(user, now))
    return done, max(0, planned - size(db, waiting(user, _today(user, now))))


def neighbor(
    db: Session, user: User, state: StudyState, now: datetime, *, forward: bool
) -> str | None:
    """오늘 본 카드 가운데 지금 카드의 바로 앞이나 뒤. 새 카드를 보고 있으면 맨 끝에 있는 셈이다."""
    key = tuple_(SenseProgress.studied_at, SenseProgress.sense_id)
    query = studied_today(user, now).with_only_columns(SenseProgress.sense_id)
    if state.past_sense:
        here = db.get_one(SenseProgress, (user.id, state.current_sense_id))
        now_key = tuple_(here.studied_at, here.sense_id)
        query = query.where(key > now_key if forward else key < now_key)
    elif state.current_sense_id:
        query = query.where(SenseProgress.sense_id != state.current_sense_id)
    order = (SenseProgress.studied_at, SenseProgress.sense_id)
    if not forward:
        order = tuple(column.desc() for column in order)
    return db.scalar(query.order_by(*order).limit(1))


def _cards(state: StudyState, user: User, *conditions) -> Select[tuple[Sense]]:
    """조건에 맞는 문제가 있는 구동사. 확인된 빈도가 있으면 빈도순, 없으면 등록순"""
    pool = filtered(state, user).where(*conditions).with_only_columns(ContentItem.sense_id)
    return (
        select(Sense)
        .join(Sense.verb)
        .where(Sense.id.in_(pool))
        .order_by(PhrasalVerb.frequency_rank.nulls_last(), Sense.position)
    )


def fresh_cards(state: StudyState, user: User) -> Select[tuple[Sense]]:
    learned = select(SenseProgress.sense_id).where(
        SenseProgress.user_id == user.id, SenseProgress.learned_at.is_not(None)
    )
    return _cards(state, user).where(Sense.id.not_in(learned))


def due_cards(state: StudyState, user: User, now: datetime) -> Select[tuple[Sense]]:
    return _cards(state, user, is_due(user, now)).where(Sense.id.not_in(waiting(user)))


def pick_card(db: Session, user: User, state: StudyState, now: datetime) -> Sense | None:
    """다음 학습 카드"""
    match state.scope:
        case Scope.review:
            query = due_cards(state, user, now)
        case Scope.favorite:
            by_sense = select(SenseFavorite.sense_id).where(SenseFavorite.user_id == user.id)
            by_card = (
                select(ContentItem.sense_id)
                .join(Favorite)
                .where(Favorite.user_id == user.id, ContentItem.sense_id.is_not(None))
            )
            query = _cards(state, user).where(
                or_(Sense.id.in_(by_sense), Sense.id.in_(by_card)), Sense.id.not_in(state.seen_ids)
            )
        case Scope.all:
            query = _cards(state, user).where(Sense.id.not_in(state.seen_ids))
        case _:
            due = db.scalar(due_cards(state, user, now).limit(1))
            if due:
                return due
            query = fresh_cards(state, user)
    return db.scalar(query.limit(1))
