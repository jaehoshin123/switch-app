"""콘텐츠(모두가 공유)와 사용자별 학습 기록을 나눠 둔다."""

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Track(StrEnum):
    word = "word"
    sentence = "sentence"
    exam = "exam"
    image = "image"


class Mode(StrEnum):
    # 복습할 것, 새 문제, 미리 복습 순서로 끊기지 않게 낸다.
    auto = "auto"
    new = "new"
    review = "review"
    mixed = "mixed"
    random = "random"


class Scope(StrEnum):
    learned = "learned"
    all = "all"
    review = "review"
    favorite = "favorite"


class Rating(StrEnum):
    again = "again"
    hard = "hard"
    good = "good"


def one_of(column: str, values: type[StrEnum]) -> CheckConstraint:
    allowed = ", ".join(f"'{v}'" for v in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=column)


class Base(DeclarativeBase):
    type_annotation_map = {str: Text, datetime: DateTime(timezone=True)}
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


# 콘텐츠


class Source(Base):
    __tablename__ = "sources"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    license: Mapped[str]
    url: Mapped[str | None]


class PhrasalVerb(Base):
    __tablename__ = "phrasal_verbs"
    id: Mapped[int] = mapped_column(primary_key=True)
    lemma: Mapped[str] = mapped_column(unique=True)
    # 근거를 확인한 빈도만 넣는다. 모르면 비워 둔다.
    frequency_rank: Mapped[int | None]


class Sense(Base):
    __tablename__ = "phrasal_verb_senses"
    id: Mapped[str] = mapped_column(primary_key=True)
    phrasal_verb_id: Mapped[int] = mapped_column(ForeignKey("phrasal_verbs.id"), index=True)
    position: Mapped[int]
    meaning: Mapped[str]
    usage_note: Mapped[str]
    separable: Mapped[bool]
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"))
    verb: Mapped[PhrasalVerb] = relationship()
    examples: Mapped[list["SenseExample"]] = relationship(
        order_by="SenseExample.position", cascade="all, delete-orphan"
    )


class SenseExample(Base):
    __tablename__ = "sense_examples"
    sense_id: Mapped[str] = mapped_column(
        ForeignKey("phrasal_verb_senses.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    english: Mapped[str]
    korean: Mapped[str]


class ImageAsset(Base):
    __tablename__ = "image_assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    # media/ 안의 파일 이름
    storage_key: Mapped[str] = mapped_column(unique=True)
    alt_text: Mapped[str]
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"))


class ContentItem(Base):
    __tablename__ = "content_items"
    __table_args__ = (
        one_of("track", Track),
        CheckConstraint("difficulty BETWEEN 1 AND 3", name="difficulty"),
        CheckConstraint("review_status IN ('sample', 'approved', 'rejected')", name="status"),
        Index("ix_content_items_pick", "track", "review_status", "topic"),
    )
    id: Mapped[str] = mapped_column(primary_key=True)
    track: Mapped[str]
    prompt: Mapped[str]
    answer: Mapped[str]
    topic: Mapped[str]
    difficulty: Mapped[int]
    pattern: Mapped[str]
    # 비슷한 표현끼리 묶어 연달아 나오지 않게 한다.
    expression_group: Mapped[str] = mapped_column(index=True)
    sense_id: Mapped[str | None] = mapped_column(ForeignKey("phrasal_verb_senses.id"), index=True)
    usage_form: Mapped[str | None]
    image_id: Mapped[int | None] = mapped_column(ForeignKey("image_assets.id"))
    exact_hash: Mapped[str] = mapped_column(unique=True)
    # sample: 사람 검수 전 예시, approved: 검수 완료, rejected: 출제하지 않음
    review_status: Mapped[str]
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"))
    sense: Mapped[Sense | None] = relationship()
    image: Mapped[ImageAsset | None] = relationship()
    alternatives: Mapped[list["AlternativeAnswer"]] = relationship(
        order_by="AlternativeAnswer.position", cascade="all, delete-orphan"
    )

    @property
    def answers(self) -> list[str]:
        return [self.answer, *(a.answer for a in self.alternatives)]


class AlternativeAnswer(Base):
    __tablename__ = "alternative_answers"
    content_id: Mapped[str] = mapped_column(
        ForeignKey("content_items.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    answer: Mapped[str]


# 사용자별 기록


def user_key() -> Mapped[int]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "num_nulls(name, email, username, password_hash) IN (0, 4)", name="account"
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    timezone: Mapped[str]
    # 가입하기 전에는 비어 있다. 아이디와 이메일은 소문자로 저장한다.
    name: Mapped[str | None]
    email: Mapped[str | None] = mapped_column(unique=True)
    username: Mapped[str | None] = mapped_column(unique=True)
    password_hash: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    # 혼합 모드에서 복습이 나오는 비율(%)
    review_ratio: Mapped[int] = mapped_column(
        CheckConstraint("review_ratio BETWEEN 0 AND 100", name="review_ratio"),
        server_default=text("30"),
    )


class LoginSession(Base):
    __tablename__ = "login_sessions"
    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime]


class PasswordReset(Base):
    """비밀번호를 다시 정할 때 쓰는 인증번호. 사용자마다 마지막에 보낸 것 하나만 쓸 수 있다."""

    __tablename__ = "password_resets"
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    code_hash: Mapped[str]
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    sent_at: Mapped[datetime]


class RateLimit(Base):
    """정한 시간 동안 몇 번 했는지. key는 해시라 누구인지 알 수 없다."""

    __tablename__ = "rate_limits"
    key: Mapped[str] = mapped_column(primary_key=True)
    count: Mapped[int]
    reset_at: Mapped[datetime]


class ContentProgress(Base):
    __tablename__ = "user_content_progress"
    user_id: Mapped[int] = user_key()
    content_id: Mapped[str] = mapped_column(ForeignKey("content_items.id"), primary_key=True)
    first_seen_at: Mapped[datetime]
    last_seen_at: Mapped[datetime]
    attempt_count: Mapped[int]


class ExpressionProgress(Base):
    """복습 일정. 문장이 아니라 표현마다 하나다."""

    __tablename__ = "user_expression_progress"
    user_id: Mapped[int] = user_key()
    track: Mapped[str] = mapped_column(primary_key=True)
    expression_group: Mapped[str] = mapped_column(primary_key=True)
    # 복습 간격의 단계. 1부터이고, 0은 "다시"를 10분 뒤에 내던 때의 기록이다.
    stage: Mapped[int]
    next_review_at: Mapped[datetime]
    started_at: Mapped[datetime]


class DailyPlan(Base):
    """그날 할 문제 수. 목표를 바꿔도 지난 날의 기록은 바뀌지 않는다."""

    __tablename__ = "daily_plans"
    user_id: Mapped[int] = user_key()
    day: Mapped[date] = mapped_column(primary_key=True)
    track: Mapped[str] = mapped_column(primary_key=True)
    # 새 문제와 복습을 더한 수
    target: Mapped[int]
    reviews: Mapped[int]
    # 새 문제 가운데 전날에서 넘어온 수
    carried: Mapped[int]


class SenseProgress(Base):
    __tablename__ = "user_sense_progress"
    user_id: Mapped[int] = user_key()
    sense_id: Mapped[str] = mapped_column(ForeignKey("phrasal_verb_senses.id"), primary_key=True)
    learned_at: Mapped[datetime | None]
    # 마지막으로 학습한 날 처음 카드를 넘긴 때. 이 뒤에 문제를 풀지 않았으면 시험에 나온다.
    studied_at: Mapped[datetime | None]
    mastery: Mapped[int] = mapped_column(server_default=text("0"))


class Favorite(Base):
    __tablename__ = "favorites"
    user_id: Mapped[int] = user_key()
    content_id: Mapped[str] = mapped_column(ForeignKey("content_items.id"), primary_key=True)


class SenseFavorite(Base):
    __tablename__ = "sense_favorites"
    user_id: Mapped[int] = user_key()
    sense_id: Mapped[str] = mapped_column(ForeignKey("phrasal_verb_senses.id"), primary_key=True)


class StudyAttempt(Base):
    __tablename__ = "study_attempts"
    __table_args__ = (
        one_of("rating", Rating),
        Index("ix_study_attempts_recent", "user_id", "track", "answered_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    content_id: Mapped[str] = mapped_column(ForeignKey("content_items.id"))
    track: Mapped[str]
    answered_at: Mapped[datetime]
    # again은 틀린 것, good은 맞은 것, 비어 있으면 채점하지 못한 것.
    # 채점이 없던 때에는 "다시"를 눌렀는지를 뜻했다.
    rating: Mapped[str | None]
    hint_used: Mapped[bool]
    # "이 구동사를 써서 말했어요" 체크박스가 있던 때의 기록
    used_target: Mapped[bool | None]
    # 처음 쓴 답과 그 채점 결과. 채점하지 못했거나 채점이 없던 때의 기록은 비어 있다.
    typed_answer: Mapped[str | None]
    correct: Mapped[bool | None]
    corrected: Mapped[str | None]
    note: Mapped[str | None]


class StudyState(Base):
    """탭마다 하나. 지금 문제와 필터를 저장해 다시 열었을 때 이어서 푼다."""

    __tablename__ = "study_states"
    __table_args__ = (one_of("track", Track), one_of("mode", Mode), one_of("scope", Scope))
    user_id: Mapped[int] = user_key()
    track: Mapped[str] = mapped_column(primary_key=True)
    goal: Mapped[int]
    mode: Mapped[str] = mapped_column(server_default="auto")
    scope: Mapped[str] = mapped_column(server_default="learned")
    topic: Mapped[str | None]
    difficulty: Mapped[int | None]
    pattern: Mapped[str | None]
    favorites_only: Mapped[bool] = mapped_column(server_default=text("false"))
    current_id: Mapped[str | None] = mapped_column(ForeignKey("content_items.id"))
    # 구동사 탭에서 보고 있는 학습 카드. current_id는 구동사 시험의 지금 문제다.
    current_sense_id: Mapped[str | None] = mapped_column(ForeignKey("phrasal_verb_senses.id"))
    # 이전 버튼으로 지난 카드를 보고 있는지
    past_sense: Mapped[bool] = mapped_column(server_default=text("false"))
    # 이전 버튼으로 지난 문제를 보고 있으면 그 기록. 지금 문제는 current_id에 그대로 남는다.
    past_id: Mapped[int | None] = mapped_column(
        ForeignKey("study_attempts.id", ondelete="SET NULL")
    )
    revealed: Mapped[bool] = mapped_column(server_default=text("false"))
    # 0 없음, 1 첫 글자, 2 구동사 전체
    hint: Mapped[int] = mapped_column(server_default=text("0"))
    typed_answer: Mapped[str | None]
    # 지금 답의 채점 결과. 채점하지 못했으면 비어 있다.
    correct: Mapped[bool | None]
    corrected: Mapped[str | None]
    note: Mapped[str | None]
    # "다시"를 눌렀으면 처음 쓴 답과 결과. 기록에는 이것을 남긴다.
    first_try: Mapped[dict | None] = mapped_column(JSONB)
    # 전체 랜덤·즐겨찾기에서 같은 세션 안의 재출제를 막는다.
    seen_ids: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))
