"""출제와 복습 규칙

복습은 문장이 아니라 표현(expression_group) 단위로 한다. 복습할 때가 되면 같은 표현이 든
문장 중 아직 안 본 것을 먼저 내서, 문장을 외우지 않고 표현을 꺼내 쓰게 한다.
"""

import random
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import Select, and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    ContentItem,
    ContentProgress,
    ExpressionProgress,
    Favorite,
    Mode,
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

SERVED = ("sample", "approved")
GROUP_GAP = 3
REVIEW_DAYS = (1, 3, 7, 14, 30, 60)
# 새 구동사를 이만큼 본 뒤부터 먼저 본 것의 문장 문제를 낸다.
SENSES_BEFORE_QUESTION = 3


def local_day(user: User, now: datetime) -> date:
    return now.astimezone(ZoneInfo(user.timezone)).date()


def local_midnight(user: User, day: date) -> datetime:
    """사용자 시간대에서 그날이 시작하는 때"""
    return datetime(day.year, day.month, day.day, tzinfo=ZoneInfo(user.timezone))


def schedule(
    user: User, stage: int, now: datetime, *, again: bool, hint: bool
) -> tuple[int, datetime]:
    """(새 단계, 다음 복습 시각). 다시 풀었으면 1일부터, 힌트를 봤으면 늘리지 않는다."""
    if again:
        stage = 1
    elif hint:
        stage = max(stage, 1)
    else:
        stage = min(stage + 1, len(REVIEW_DAYS))
    # 몇 시에 풀었든 그날이 되면 바로 복습할 수 있게 하루의 시작에 맞춘다.
    day = local_day(user, now) + timedelta(days=REVIEW_DAYS[stage - 1])
    return stage, local_midnight(user, day)


def record(
    db: Session, user: User, card: ContentItem, now: datetime, *, again: bool, hint: bool
) -> None:
    """푼 결과를 표현의 복습 일정에 반영한다."""
    key = (user.id, card.track, card.expression_group)
    progress = db.get(ExpressionProgress, key)
    if progress is None:
        progress = ExpressionProgress(
            user_id=user.id,
            track=card.track,
            expression_group=card.expression_group,
            stage=0,
            started_at=now,
        )
        db.add(progress)
    elif not again and progress.stage > 0 and progress.next_review_at > now:
        # 때가 되기 전에 미리 푼 것으로는 간격을 늘리지 않는다.
        return
    progress.stage, progress.next_review_at = schedule(
        user, progress.stage, now, again=again, hint=hint
    )


def _expression(user: User, *conditions):
    return exists().where(
        ExpressionProgress.user_id == user.id,
        ExpressionProgress.track == ContentItem.track,
        ExpressionProgress.expression_group == ContentItem.expression_group,
        *conditions,
    )


def is_fresh(user: User):
    """한 번도 풀지 않은 문제"""
    return ~exists().where(
        ContentProgress.user_id == user.id, ContentProgress.content_id == ContentItem.id
    )


def is_due(user: User, now: datetime):
    return _expression(user, ExpressionProgress.next_review_at <= now)


def is_favorite(user: User):
    return exists().where(Favorite.user_id == user.id, Favorite.content_id == ContentItem.id)


def filtered(state: StudyState, user: User) -> Select[tuple[ContentItem]]:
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


def is_guided(state: StudyState) -> bool:
    """복습, 새 문제, 미리 복습을 알아서 이어 주는 기본 모드인지"""
    if state.track == Track.exam:
        return state.scope == Scope.learned
    return state.mode == Mode.auto


def pick_next(
    db: Session, user: User, state: StudyState, now: datetime
) -> ContentItem | Sense | None:
    """다음 문제나 새 구동사. 조건에 맞는 것이 없으면 None이다."""
    pool = filtered(state, user)
    fresh = is_fresh(user)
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

    # 푼 적이 있는 표현. 문제별 기록은 안 본 문장을 먼저 내는 데 쓴다.
    started = pool.join(
        ExpressionProgress,
        and_(
            ExpressionProgress.user_id == user.id,
            ExpressionProgress.track == ContentItem.track,
            ExpressionProgress.expression_group == ContentItem.expression_group,
        ),
    ).outerjoin(
        ContentProgress,
        and_(ContentProgress.user_id == user.id, ContentProgress.content_id == ContentItem.id),
    )
    last_seen = ContentProgress.last_seen_at

    def pick_due() -> ContentItem | None:
        return db.scalar(
            started.where(ExpressionProgress.next_review_at <= now)
            .order_by(
                ExpressionProgress.stage,
                ExpressionProgress.next_review_at,
                last_seen.nulls_first(),
                func.random(),
            )
            .limit(1)
        )

    def pick_early() -> ContentItem | None:
        """풀 것이 없을 때 미리 하는 복습. 오늘 안 푼 것, 약한 것, 오래된 것 순서"""
        today = func.date(func.timezone(user.timezone, last_seen)) == func.date(
            func.timezone(user.timezone, now)
        )
        return db.scalar(
            started.order_by(
                repeated_group,
                func.coalesce(today, False),
                ExpressionProgress.stage,
                last_seen.nulls_first(),
                func.random(),
            ).limit(1)
        )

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
                return pick_due() or pick(pool.where(fresh))
            case _:
                return pick_phrasal(db, user, pool, pick_due) or pick_early()

    match state.mode:
        case Mode.new:
            return pick(pool.where(fresh))
        case Mode.review:
            return pick_due()
        case Mode.random:
            return pick(pool.where(unseen))
        case Mode.mixed:
            if random.random() * 100 < user.review_ratio:
                return pick_due() or pick(pool.where(fresh))
            return pick(pool.where(fresh)) or pick_due()
        case _:
            # 푼 표현의 다른 문장은 새 문제로 쓰지 않고 복습 때 내려고 남겨 둔다.
            return pick_due() or pick(pool.where(~_expression(user))) or pick_early()


def pick_phrasal(
    db: Session, user: User, pool: Select[tuple[ContentItem]], pick_due
) -> ContentItem | Sense | None:
    """새 구동사를 보여 주고, 두세 장 뒤에 그 구동사를 쓰는 문장 문제를 낸다."""
    waiting = (
        pool.join(
            SenseProgress,
            and_(SenseProgress.user_id == user.id, SenseProgress.sense_id == ContentItem.sense_id),
        )
        .where(SenseProgress.learned_at.is_not(None), ~_expression(user))
        .order_by(SenseProgress.learned_at, ContentItem.sense_id, func.random())
    )
    senses = select(func.count(waiting.subquery().c.sense_id.distinct()))
    if db.scalar(senses) >= SENSES_BEFORE_QUESTION:
        return db.scalar(waiting.limit(1))
    if due := pick_due():
        return due
    learned = select(SenseProgress.sense_id).where(
        SenseProgress.user_id == user.id, SenseProgress.learned_at.is_not(None)
    )
    new_sense = db.scalar(
        select(Sense)
        .join(Sense.verb)
        .where(Sense.id.in_(pool.with_only_columns(ContentItem.sense_id)), Sense.id.not_in(learned))
        .order_by(PhrasalVerb.frequency_rank.nulls_last(), Sense.position)
        .limit(1)
    )
    return new_sense or db.scalar(waiting.limit(1))


def advance(db: Session, user: User, state: StudyState, now: datetime) -> None:
    picked = pick_next(db, user, state, now)
    state.current_id = picked.id if isinstance(picked, ContentItem) else None
    state.current_sense_id = picked.id if isinstance(picked, Sense) else None
    state.past_id = None
    state.revealed = False
    state.retried = False
    state.hint = 0
    state.typed_answer = None
