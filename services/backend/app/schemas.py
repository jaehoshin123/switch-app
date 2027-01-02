from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel

from app.models import Mode, Scope


class Api(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class ImageOut(Api):
    src: str
    alt: str


class TargetOut(Api):
    verb: str
    meaning: str
    form: str | None


class AnswerOut(Api):
    """정답을 확인한 뒤에만 내려보낸다."""

    answers: list[str]
    typed: str | None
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


class FiltersOut(Api):
    mode: Mode
    scope: Scope
    topic: str | None
    difficulty: int | None
    pattern: str | None
    favorites_only: bool
    goal: int
    review_ratio: int


class StudyOut(Api):
    card: CardOut | None
    has_previous: bool
    filters: FiltersOut
    today: int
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
    mode: Mode = Mode.new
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


class NextIn(CardIn):
    used_target: bool = False


class FavoriteIn(Api):
    on: bool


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
