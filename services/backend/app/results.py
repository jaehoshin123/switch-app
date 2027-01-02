"""오늘 맞고 틀린 문제

문장은 기계가 채점할 수 없어서, 막힘없이 넘긴 문제를 맞은 것으로 본다.
오답: 다시를 눌렀거나, 힌트를 봤거나, 직접 쓴 영단어가 정답과 다른 문제
"""

import re
import unicodedata
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Rating, StudyAttempt, Track, User
from app.scheduler import local_midnight


def same_word(answers: list[str], typed: str) -> bool:
    """대소문자, 띄어쓰기, 문장부호 차이는 무시한다. 웹의 compare.ts와 같은 규칙이다."""

    def flat(text: str) -> str:
        text = unicodedata.normalize("NFKC", text).lower().replace("‘", "'").replace("’", "'")
        return re.sub(r"[^\w']|_", "", text)

    return flat(typed) in {flat(answer) for answer in answers}


def first_attempts(db: Session, user: User, track: Track, day: date) -> list[StudyAttempt]:
    """그날 푼 문제마다 처음 푼 기록. 다시 풀어 맞혀도 정답률은 바뀌지 않는다."""
    first = (
        select(StudyAttempt.id)
        .where(
            StudyAttempt.user_id == user.id,
            StudyAttempt.track == track,
            StudyAttempt.answered_at >= local_midnight(user, day),
            StudyAttempt.answered_at < local_midnight(user, day + timedelta(days=1)),
        )
        .distinct(StudyAttempt.content_id)
        .order_by(StudyAttempt.content_id, StudyAttempt.id)
    )
    return list(
        db.scalars(select(StudyAttempt).where(StudyAttempt.id.in_(first)).order_by(StudyAttempt.id))
    )


def mistake(attempt: StudyAttempt, answers: list[str]) -> str | None:
    """틀린 까닭. 맞았으면 None"""
    if attempt.rating == Rating.again:
        return "again"
    if attempt.hint_used:
        return "hint"
    typed = attempt.typed_answer
    if attempt.track == Track.word and typed and not same_word(answers, typed):
        return "typed"
    return None
