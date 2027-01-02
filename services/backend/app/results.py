"""오늘 맞고 틀린 문제"""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import StudyAttempt, Track, User
from app.scheduler import local_midnight


def first_attempts(db: Session, user: User, track: Track, day: date) -> list[StudyAttempt]:
    """그날 채점한 문제마다 처음 푼 기록. 나중에 다시 풀어 맞혀도 정답률은 바뀌지 않는다."""
    first = (
        select(StudyAttempt.id)
        .where(
            StudyAttempt.user_id == user.id,
            StudyAttempt.track == track,
            StudyAttempt.correct.is_not(None),
            StudyAttempt.answered_at >= local_midnight(user, day),
            StudyAttempt.answered_at < local_midnight(user, day + timedelta(days=1)),
        )
        .distinct(StudyAttempt.content_id)
        .order_by(StudyAttempt.content_id, StudyAttempt.id)
    )
    return list(
        db.scalars(select(StudyAttempt).where(StudyAttempt.id.in_(first)).order_by(StudyAttempt.id))
    )
