from datetime import date, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel

from app.models import Mode, Scope, Track


class Api(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class ImageOut(Api):
    src: str
    alt: str


class TargetOut(Api):
    verb: str
    meaning: str
    form: str | None
    # answers의 문장마다 이 구동사를 썼는지
    used: list[bool]


class AnswerOut(Api):
    """정답을 확인한 뒤에만 내려보낸다."""

    answers: list[str]
    typed: str | None
    # 채점 결과. 채점하지 못했거나 채점이 없던 때의 기록이면 비어 있다.
    correct: bool | None
    # 틀린 곳만 고친 영어와 짧은 설명
    corrected: str | None
    note: str | None
    target: TargetOut | None


class CardOut(Api):
    id: str
    prompt: str
    image: ImageOut | None
    favorite: bool
    # 활용 시험에서 연 힌트
    hint: str | None
    # 활용 시험: 학습한 구동사 중에서 고르는 힌트. 목표 구동사를 아직 학습하지 않았으면 비어 있다.
    learned_verbs: list[str]
    hint_level: int
    answer: AnswerOut | None
    # 이전 버튼으로 다시 보는 지난 문제
    past: bool
    # 전에 푼 적이 있는 문제
    seen: bool


class FiltersOut(Api):
    mode: Mode
    scope: Scope
    topic: str | None
    difficulty: int | None
    pattern: str | None
    favorites_only: bool
    goal: int
    review_ratio: int


class ExampleOut(Api):
    en: str
    ko: str


class SenseOut(Api):
    id: str
    verb: str
    meaning: str
    usage: str
    separable: bool
    examples: list[ExampleOut]
    learned: bool
    favorite: bool


class ExamOut(Api):
    """구동사 시험 진행 상황"""

    done: int
    total: int


class StudyOut(Api):
    # 구동사 탭에서는 시험 문제
    card: CardOut | None
    has_previous: bool
    # 구동사 학습 카드
    sense: SenseOut | None
    has_previous_sense: bool
    exam: ExamOut | None
    filters: FiltersOut
    today: int
    # 오늘 할 양. 그중 복습할 것과 전날에서 넘어온 새 문제
    target: int
    reviews: int
    carried: int
    fresh_count: int
    due_count: int
    total: int
    seen_count: int
    topics: list[str]
    patterns: list[str]
    # 직전 문제를 입력으로 풀었으면 입력 칸에 바로 커서를 둔다.
    last_typed: bool


class FiltersIn(Api):
    """보낸 항목만 바꾼다. topic, difficulty, pattern의 null은 전체를 뜻한다."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")
    mode: Mode = Mode.auto
    scope: Scope = Scope.learned
    topic: str | None = None
    difficulty: Annotated[int, Field(ge=1, le=3)] | None = None
    pattern: str | None = None
    favorites_only: bool = False
    goal: Annotated[int, Field(ge=1, le=1000)] = 1
    review_ratio: Annotated[int, Field(ge=0, le=100)] = 30


class CardIn(Api):
    """card_id가 서버의 지금 문제와 다르면 409. 두 창에서 같은 문제를 겹쳐 처리하지 않는다."""

    card_id: str


class RevealIn(CardIn):
    typed: Annotated[str, Field(max_length=300)] = ""


class SenseIn(Api):
    sense_id: str


class FavoriteIn(Api):
    on: bool


class TodayOut(Api):
    track: Track
    done: int
    target: int
    reviews: int
    carried: int


class MistakeOut(Api):
    id: str
    prompt: str
    image: ImageOut | None
    answers: list[str]
    typed: str | None
    corrected: str | None
    note: str | None


class ResultOut(Api):
    """한 탭의 오늘 결과"""

    # done에는 채점하지 못한 것도 들어간다.
    done: int
    target: int
    correct: int
    mistakes: list[MistakeOut]


class DayOut(Api):
    date: date
    # 그날 푼 문제 수
    solved: int
    # 그날 할 양 가운데 한 것과 전체. 계획이 없던 날은 target이 0이다.
    done: int
    target: int


class HomeOut(Api):
    day: date
    today: list[TodayOut]
    # 요청한 달에서 기록이나 계획이 있는 날만
    days: list[DayOut]


Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9_]{4,20}$"),
]

Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=254, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$"
    ),
    AfterValidator(str.lower),
]
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]


class LoginIn(Api):
    username: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True)]
    password: Annotated[str, Field(max_length=128)]


class SignupIn(Api):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
    email: Email
    username: Username
    password: NewPassword


class ForgotIn(Api):
    email: Email


class ResetIn(Api):
    email: Email
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\s*[0-9]{8}\s*$")]
    password: NewPassword


class ProfileOut(Api):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)
    name: str
    email: str
    username: str
    created_at: datetime


class AccountOut(Api):
    # 로그인하지 않았으면 null
    profile: ProfileOut | None
    answered: int
    learned: int
