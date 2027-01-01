"""출제와 복습 규칙."""

import random
from datetime import datetime, timedelta

from sqlalchemy import Select, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    ContentItem,
    ContentProgress,
    Favorite,
    Mode,
    Rating,
    Scope,
    SenseFavorite,
    SenseProgress,
    StudyAttempt,
    StudyState,
    Track,
    User,
)

SERVED = ("sample", "approved")
GROUP_GAP = 3
GOOD_DAYS = (1, 3, 7, 14)


def schedule(rating: Rating, mastery: int, now: datetime) -> tuple[int, datetime]:
    """못함 10분, 애매함 4시간(당일), 잘함 1일 → 3일 → 7일 → 14일"""
    if rating == Rating.again:
        return 0, now + timedelta(minutes=10)
    if rating == Rating.hard:
        return min(mastery, 1), now + timedelta(hours=4)
    return mastery + 1, now + timedelta(days=GOOD_DAYS[min(mastery, 3)])


def _progress(user: User, *conditions):
    return exists().where(
        ContentProgress.user_id == user.id,
        ContentProgress.content_id == ContentItem.id,
        *conditions,
    )


def is_fresh(user: User):
    return ~_progress(user)


def is_due(user: User, now: datetime):
    return _progress(user, ContentProgress.next_review_at <= now)


def is_favorite(user: User):
    return exists().where(Favorite.user_id == user.id, Favorite.content_id == ContentItem.id)


def filtered(user: User, state: StudyState) -> Select[tuple[ContentItem]]:
    """현재 필터에 맞고 출제해도 되는 문제"""
    query = select(ContentItem).where(
        ContentItem.track == state.track, ContentItem.review_status.in_(SERVED)
    )
    if state.topic:
        query = query.where(ContentItem.topic == state.topic)
    if state.difficulty:
        query = query.where(ContentItem.difficulty == state.difficulty)
    if state.pattern:
        query = query.where(ContentItem.pattern == state.pattern)
    if state.favorites_only:
        query = query.where(is_favorite(user))
    return query


def pick_next(db: Session, user: User, state: StudyState, now: datetime) -> ContentItem | None:
    """다음 문제. 조건에 맞는 것이 없으면 None이며, 다른 문제를 몰래 섞지 않는다."""
    pool = filtered(user, state)
    fresh, due = is_fresh(user), is_due(user, now)
    recent = select(StudyAttempt.content_id).where(
        StudyAttempt.user_id == user.id, StudyAttempt.track == state.track
    )
    recent = recent.order_by(StudyAttempt.id.desc()).limit(GROUP_GAP)
    groups = db.scalars(
        select(ContentItem.expression_group).where(ContentItem.id.in_(recent))
    ).all()
    repeated_group = ContentItem.expression_group.in_(groups)

    def pick(query: Select[tuple[ContentItem]], *first) -> ContentItem | None:
        return db.scalar(query.order_by(*first, repeated_group, func.random()).limit(1))

    def pick_due() -> ContentItem | None:
        mastery = (
            select(ContentProgress.mastery)
            .where(ContentProgress.user_id == user.id, ContentProgress.content_id == ContentItem.id)
            .scalar_subquery()
        )
        return pick(pool.where(due), mastery)

    unseen = ContentItem.id.not_in(state.seen_ids)

    if state.track == Track.exam:
        match state.scope:
            case Scope.review:
                return pick_due()
            case Scope.favorite:
                sense_favorite = exists().where(
                    SenseFavorite.user_id == user.id, SenseFavorite.sense_id == ContentItem.sense_id
                )
                return pick(pool.where(unseen, or_(is_favorite(user), sense_favorite)))
            case Scope.all:
                return pick(pool.where(or_(fresh, due)))
            case _:
                # 학습 완료한 구동사를 먼저, 다 풀었으면 나머지
                learned = exists().where(
                    SenseProgress.user_id == user.id,
                    SenseProgress.sense_id == ContentItem.sense_id,
                    SenseProgress.learned_at.is_not(None),
                )
                return pick(pool.where(or_(fresh, due)), learned.desc())

    match state.mode:
        case Mode.review:
            return pick_due()
        case Mode.random:
            return pick(pool.where(unseen))
        case Mode.mixed:
            if random.random() * 100 < user.review_ratio:
                return pick_due() or pick(pool.where(fresh))
            return pick(pool.where(fresh)) or pick_due()
        case _:
            return pick(pool.where(fresh))


def advance(db: Session, user: User, state: StudyState, now: datetime) -> None:
    card = pick_next(db, user, state, now)
    state.current_id = card.id if card else None
    state.revealed = False
    state.hint = 0
    state.typed_answer = None
