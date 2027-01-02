"""하루 학습량: 새 문제 몇 개 + 그날 복습할 것

못 한 새 문제는 다음 날로 넘어간다. 못 한 복습은 일정이 그대로 남아 다음 날 다시 잡힌다.
"""

from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import (
    ContentItem,
    DailyPlan,
    ExpressionProgress,
    StudyAttempt,
    StudyState,
    Track,
    User,
)
from app.scheduler import SERVED, local_day, local_midnight

# 하루 새 문제 수. 모두 더해 10개다.
DEFAULT_GOALS = {Track.word: 4, Track.sentence: 3, Track.exam: 2, Track.image: 1}


def done_by_day(db: Session, user: User, first: date, last: date) -> dict[tuple[date, str], int]:
    """(날짜, 탭)별로 푼 문제 수. 같은 문제는 하루에 한 번만 센다."""
    day = func.date(func.timezone(user.timezone, StudyAttempt.answered_at)).label("day")
    rows = db.execute(
        select(day, StudyAttempt.track, func.count(StudyAttempt.content_id.distinct()))
        .where(
            StudyAttempt.user_id == user.id,
            StudyAttempt.answered_at >= local_midnight(user, first),
            StudyAttempt.answered_at < local_midnight(user, last + timedelta(days=1)),
        )
        .group_by(day, StudyAttempt.track)
    )
    return {(d, track): count for d, track, count in rows}


def _goals(db: Session, user: User) -> dict[str, int]:
    saved = db.execute(
        select(StudyState.track, StudyState.goal).where(StudyState.user_id == user.id)
    )
    return {**DEFAULT_GOALS, **{track: goal for track, goal in saved}}


def _expressions(db: Session, user: User, *conditions) -> dict[str, int]:
    """탭마다 조건에 맞는, 푼 적 있는 표현 수"""
    rows = db.execute(
        select(ExpressionProgress.track, func.count())
        .where(
            ExpressionProgress.user_id == user.id,
            # 내려간 문제만 남은 표현은 뺀다.
            select(ContentItem.id)
            .where(
                ContentItem.track == ExpressionProgress.track,
                ContentItem.expression_group == ExpressionProgress.expression_group,
                ContentItem.review_status.in_(SERVED),
            )
            .exists(),
            *conditions,
        )
        .group_by(ExpressionProgress.track)
    )
    return {track: count for track, count in rows}


def _started(db: Session, user: User, day: date) -> dict[str, int]:
    """그날 처음 푼 표현 수"""
    return _expressions(
        db,
        user,
        ExpressionProgress.started_at >= local_midnight(user, day),
        ExpressionProgress.started_at < local_midnight(user, day + timedelta(days=1)),
    )


def _available(db: Session, user: User, today: date) -> dict[str, int]:
    """오늘 새로 풀 수 있는(이미 푼 것 포함) 표현 수"""
    rows = db.execute(
        select(ContentItem.track, func.count(ContentItem.expression_group.distinct()))
        .where(ContentItem.review_status.in_(SERVED))
        .group_by(ContentItem.track)
    )
    before = _expressions(db, user, ExpressionProgress.started_at < local_midnight(user, today))
    return {track: count - before.get(track, 0) for track, count in rows}


def _carry(goal: int, last: DailyPlan | None, started: int, today: date) -> int:
    """지난 학습일에 못 한 새 문제. 오래 쉬어도 끝없이 쌓이지 않게 하루치까지만 넘긴다."""
    if last is None:
        return 0
    if last.day < today - timedelta(days=1):
        return goal
    return min(goal, max(0, last.target - last.reviews - started))


def today_plans(db: Session, user: User, now: datetime) -> dict[str, DailyPlan]:
    """오늘 할 양. 그날 처음 열 때 정한다. 남은 문제보다 많이 잡지 않는다."""
    today = local_day(user, now)
    query = select(DailyPlan).where(DailyPlan.user_id == user.id, DailyPlan.day == today)
    plans = {p.track: p for p in db.scalars(query)}
    if len(plans) == len(Track):
        return plans

    last_day = db.scalar(
        select(func.max(DailyPlan.day)).where(DailyPlan.user_id == user.id, DailyPlan.day < today)
    )
    last, started = {}, {}
    if last_day:
        past = select(DailyPlan).where(DailyPlan.user_id == user.id, DailyPlan.day == last_day)
        last = {p.track: p for p in db.scalars(past)}
        started = _started(db, user, last_day)
    goals, available = _goals(db, user), _available(db, user, today)
    due = _expressions(
        db,
        user,
        ExpressionProgress.started_at < local_midnight(user, today),
        ExpressionProgress.next_review_at < local_midnight(user, today + timedelta(days=1)),
    )
    rows = []
    for track in Track:
        goal, reviews = goals[track], due.get(track, 0)
        carried = _carry(goal, last.get(track), started.get(track, 0), today)
        fresh = min(goal + carried, available.get(track, 0))
        rows.append(
            {
                "user_id": user.id,
                "day": today,
                "track": track,
                "target": fresh + reviews,
                "reviews": reviews,
                "carried": max(0, fresh - goal),
            }
        )
    # 여러 탭이 동시에 열려도 먼저 정한 것을 쓴다.
    db.execute(insert(DailyPlan).values(rows).on_conflict_do_nothing())
    return {p.track: p for p in db.scalars(query)}


def change_goal(db: Session, user: User, track: str, goal: int, now: datetime) -> None:
    """목표를 바꾸면 오늘 할 양에도 바로 반영한다. 넘어온 양은 그대로 둔다."""
    plan = today_plans(db, user, now)[track]
    available = _available(db, user, local_day(user, now)).get(track, 0)
    plan.target = plan.reviews + min(goal + plan.carried, available)
