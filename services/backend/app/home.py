"""홈 화면: 오늘 할 양과 한 달 기록"""

from calendar import monthrange
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app import schemas as s
from app.account import CurrentUser, Db, Now
from app.models import ContentItem, DailyPlan, Track
from app.plans import done_by_day, today_plans
from app.results import first_attempts
from app.scheduler import local_day
from app.study import image_out

router = APIRouter(prefix="/api/home", tags=["home"])


@router.get("")
def read(
    db: Db,
    user: CurrentUser,
    now: Now,
    month: Annotated[str | None, Query(pattern=r"^20\d\d-(0[1-9]|1[0-2])$")] = None,
) -> s.HomeOut:
    """month(YYYY-MM)가 없으면 이번 달"""
    today = local_day(user, now)
    plans = today_plans(db, user, now)
    first = date.fromisoformat(f"{month}-01") if month else today.replace(day=1)
    last = first.replace(day=monthrange(first.year, first.month)[1])

    done = done_by_day(db, user, first, last)
    today_done = done_by_day(db, user, today, today)
    days: dict[date, s.DayOut] = {}

    def day_of(day: date) -> s.DayOut:
        return days.setdefault(day, s.DayOut(date=day, solved=0, done=0, target=0))

    for (day, _), count in done.items():
        day_of(day).solved += count
    for plan in db.scalars(
        select(DailyPlan).where(
            DailyPlan.user_id == user.id, DailyPlan.day >= first, DailyPlan.day <= last
        )
    ):
        row = day_of(plan.day)
        row.target += plan.target
        # 한 탭을 더 풀었다고 다른 탭을 한 것으로 치지 않는다.
        row.done += min(plan.target, done.get((plan.day, plan.track), 0))

    return s.HomeOut(
        day=today,
        today=[
            s.TodayOut(
                track=track,
                done=today_done.get((today, track), 0),
                target=plans[track].target,
                reviews=plans[track].reviews,
                carried=plans[track].carried,
            )
            for track in Track
        ],
        days=[days[day] for day in sorted(days)],
    )


@router.get("/{track}")
def read_result(track: Track, db: Db, user: CurrentUser, now: Now) -> s.ResultOut:
    """오늘 이 탭에서 맞고 틀린 문제"""
    today = local_day(user, now)
    attempts = first_attempts(db, user, track, today)
    mistakes = []
    for attempt in attempts:
        if attempt.correct:
            continue
        card = db.get_one(ContentItem, attempt.content_id)
        mistakes.append(
            s.MistakeOut(
                id=card.id,
                prompt=card.prompt,
                image=image_out(card),
                answers=card.answers,
                typed=attempt.typed_answer,
                corrected=attempt.corrected,
                note=attempt.note,
            )
        )
    return s.ResultOut(
        done=done_by_day(db, user, today, today).get((today, track), 0),
        target=today_plans(db, user, now)[track].target,
        correct=len(attempts) - len(mistakes),
        mistakes=mistakes,
    )
