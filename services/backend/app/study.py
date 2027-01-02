"""네 가지 연습(영단어, 문장, 활용 시험, 이미지)의 학습 흐름"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import phrasal
from app import schemas as s
from app.account import CurrentUser, Db, Now
from app.library import mark_learned, sense_out
from app.models import (
    ContentItem,
    ContentProgress,
    ExpressionProgress,
    Favorite,
    PhrasalVerb,
    Rating,
    Sense,
    SenseFavorite,
    SenseProgress,
    StudyAttempt,
    StudyState,
    Track,
    User,
)
from app.plans import DEFAULT_GOALS, change_goal, done_by_day, today_plans
from app.scheduler import SERVED, advance, filtered, is_due, is_fresh, is_guided, local_day, record

router = APIRouter(prefix="/api/study", tags=["study"])

HINT_VERBS = 4
MEDIA_URL = "/api/media"


def locked_state(track: Track, db: Db, user: CurrentUser) -> StudyState:
    """같은 탭의 요청을 한 번에 하나씩 처리한다."""
    db.execute(
        insert(StudyState)
        .values(user_id=user.id, track=track, goal=DEFAULT_GOALS[track])
        .on_conflict_do_nothing()
    )
    return db.scalars(
        select(StudyState)
        .where(StudyState.user_id == user.id, StudyState.track == track)
        .with_for_update()
    ).one()


State = Annotated[StudyState, Depends(locked_state)]


def current_card(db: Session, state: StudyState, card_id: str) -> ContentItem:
    if state.past_id or state.current_sense_id or state.current_id != card_id:
        raise HTTPException(409, "지금 문제가 바뀌었습니다.")
    return db.get_one(ContentItem, card_id)


def past_attempts(user: User, state: StudyState):
    """이 탭에서 푼 기록. 내려간 문제는 뺀다."""
    return (
        select(StudyAttempt)
        .join(ContentItem)
        .where(
            StudyAttempt.user_id == user.id,
            StudyAttempt.track == state.track,
            ContentItem.review_status.in_(SERVED),
        )
    )


def previous_attempt(db: Session, user: User, state: StudyState) -> StudyAttempt | None:
    query = past_attempts(user, state).order_by(StudyAttempt.id.desc()).limit(1)
    if state.past_id is not None:
        query = query.where(StudyAttempt.id < state.past_id)
    return db.scalar(query)


def learned_verbs(db: Session, user: User, card: ContentItem) -> list[str]:
    """학습한 구동사 몇 개. 정답이 섞여 있고, 같은 문제에서는 늘 같은 목록이다."""
    target = card.sense.verb.lemma
    learned = db.scalars(
        select(PhrasalVerb.lemma)
        .join(Sense)
        .join(SenseProgress)
        .where(SenseProgress.user_id == user.id, SenseProgress.learned_at.is_not(None))
        .group_by(PhrasalVerb.lemma)
        .order_by(func.md5(PhrasalVerb.lemma + card.id))
    ).all()
    if target not in learned:
        return []
    others = [verb for verb in learned if verb != target]
    return sorted([target, *others[: HINT_VERBS - 1]])


def kind_of(db: Session, user: User, card: ContentItem, now: datetime) -> str:
    progress = db.get(ExpressionProgress, (user.id, card.track, card.expression_group))
    if progress is None:
        return "new"
    return "early" if progress.stage and progress.next_review_at > now else "review"


def card_out(
    db: Session,
    user: User,
    state: StudyState,
    card: ContentItem,
    past: StudyAttempt | None,
    now: datetime,
) -> s.CardOut:
    verb = card.sense.verb.lemma if card.sense else None
    answer = None
    if past or state.revealed:
        answers = [card.answer, *(a.answer for a in card.alternatives)]
        target = card.sense and s.TargetOut(
            verb=verb,
            meaning=card.sense.meaning,
            form=card.usage_form,
            used=[phrasal.uses(verb, x) for x in answers],
        )
        answer = s.AnswerOut(
            answers=answers,
            typed=(past or state).typed_answer,
            target=target,
        )
    return s.CardOut(
        id=card.id,
        prompt=card.prompt,
        image=card.image
        and s.ImageOut(src=f"{MEDIA_URL}/{card.image.storage_key}", alt=card.image.alt_text),
        favorite=db.get(Favorite, (user.id, card.id)) is not None,
        hint=None if past else verb and {0: None, 1: f"{verb[0]}…"}.get(state.hint, verb),
        hint_level=0 if past else state.hint,
        learned_verbs=learned_verbs(db, user, card) if card.sense else [],
        answer=answer,
        past=past is not None,
        kind=kind_of(db, user, card, now) if is_guided(state) and not past else None,
    )


def study_out(db: Session, user: User, state: StudyState, now: datetime) -> s.StudyOut:
    db.flush()
    pool = filtered(state, user)

    def count(*conditions) -> int:
        return db.scalar(select(func.count()).select_from(pool.where(*conditions).subquery()))

    served = (ContentItem.track == state.track, ContentItem.review_status.in_(SERVED))

    def options(column) -> list[str]:
        return list(db.scalars(select(column).where(*served).distinct().order_by(column)))

    last_typed = db.scalar(
        select(StudyAttempt.typed_answer)
        .where(StudyAttempt.user_id == user.id, StudyAttempt.track == state.track)
        .order_by(StudyAttempt.id.desc())
        .limit(1)
    )
    past = db.get(StudyAttempt, state.past_id) if state.past_id else None
    card_id = past.content_id if past else state.current_id
    card = db.get(ContentItem, card_id) if card_id else None
    sense = None
    if state.current_sense_id and not past:
        card = None
        sense = db.get_one(Sense, state.current_sense_id)
        progress = db.get(SenseProgress, (user.id, sense.id))
        sense = sense_out(
            sense,
            learned=bool(progress and progress.learned_at),
            favorite=db.get(SenseFavorite, (user.id, sense.id)) is not None,
        )
    plan = today_plans(db, user, now)[state.track]
    today = local_day(user, now)
    return s.StudyOut(
        card=card and card_out(db, user, state, card, past, now),
        sense=sense,
        has_previous=previous_attempt(db, user, state) is not None,
        filters=s.FiltersOut(
            mode=state.mode,
            scope=state.scope,
            topic=state.topic,
            difficulty=state.difficulty,
            pattern=state.pattern,
            favorites_only=state.favorites_only,
            goal=state.goal,
            review_ratio=user.review_ratio,
        ),
        today=done_by_day(db, user, today, today).get((today, state.track), 0),
        target=plan.target,
        reviews=plan.reviews,
        carried=plan.carried,
        fresh_count=count(is_fresh(user)),
        due_count=db.scalar(
            select(func.count(ContentItem.expression_group.distinct())).where(
                ContentItem.id.in_(pool.where(is_due(user, now)).with_only_columns(ContentItem.id))
            )
        ),
        total=db.scalar(select(func.count()).select_from(ContentItem).where(*served)),
        seen_count=len(state.seen_ids),
        topics=options(ContentItem.topic),
        patterns=options(ContentItem.pattern),
        last_typed=bool(last_typed),
    )


@router.get("/{track}")
def read(db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """지금 문제를 돌려준다. 문제가 없을 때만 새로 고른다."""
    card = db.get(ContentItem, state.current_id) if state.current_id else None
    if not state.current_sense_id and (card is None or card.review_status not in SERVED):
        advance(db, user, state, now)
    return study_out(db, user, state, now)


@router.patch("/{track}/filters")
def change_filters(
    body: s.FiltersIn, db: Db, user: CurrentUser, state: State, now: Now
) -> s.StudyOut:
    changes = body.model_dump(exclude_unset=True)
    if "review_ratio" in changes:
        user.review_ratio = changes.pop("review_ratio")
    if "goal" in changes:
        state.goal = changes.pop("goal")
        change_goal(db, user, state.track, state.goal, now)
    if changes:
        for key, value in changes.items():
            setattr(state, key, value)
        state.seen_ids = []
        db.flush()
        advance(db, user, state, now)
    return study_out(db, user, state, now)


@router.post("/{track}/restart")
def restart(db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """전체 랜덤·즐겨찾기를 처음부터 다시 푼다."""
    state.seen_ids = []
    db.flush()
    advance(db, user, state, now)
    return study_out(db, user, state, now)


@router.post("/{track}/hint")
def hint(body: s.CardIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    card = current_card(db, state, body.card_id)
    if card.sense_id and not state.revealed:
        state.hint = min(state.hint + 1, 2)
    return study_out(db, user, state, now)


@router.post("/{track}/reveal")
def reveal(body: s.RevealIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    current_card(db, state, body.card_id)
    if not state.revealed:
        state.revealed = True
        state.typed_answer = body.typed.strip() or None
    return study_out(db, user, state, now)


@router.post("/{track}/retry")
def retry(body: s.CardIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """정답을 보기 전으로 돌아가 같은 문제를 다시 푼다."""
    current_card(db, state, body.card_id)
    if state.revealed:
        state.revealed = False
        state.retried = True
        state.hint = 0
        state.typed_answer = None
    return study_out(db, user, state, now)


@router.post("/{track}/previous")
def previous(db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """지난 문제를 정답과 함께 다시 보여 준다. 더 없으면 그대로 둔다."""
    if attempt := previous_attempt(db, user, state):
        state.past_id = attempt.id
    return study_out(db, user, state, now)


@router.post("/{track}/next")
def next_card(body: s.CardIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """지난 문제를 보고 있으면 한 칸 앞으로 가고, 아니면 푼 것으로 기록하고 새 문제를 낸다."""
    if state.past_id is not None:
        if db.get_one(StudyAttempt, state.past_id).content_id != body.card_id:
            raise HTTPException(409, "지금 문제가 바뀌었습니다.")
        state.past_id = db.scalar(
            past_attempts(user, state)
            .where(StudyAttempt.id > state.past_id)
            .order_by(StudyAttempt.id)
            .with_only_columns(StudyAttempt.id)
            .limit(1)
        )
        return study_out(db, user, state, now)

    card = current_card(db, state, body.card_id)
    if not state.revealed:
        raise HTTPException(409, "정답을 확인한 뒤에 넘어갈 수 있습니다.")

    progress = db.get(ContentProgress, (user.id, card.id))
    if progress is None:
        progress = ContentProgress(
            user_id=user.id,
            content_id=card.id,
            first_seen_at=now,
            attempt_count=0,
        )
        db.add(progress)
    progress.last_seen_at = now
    progress.attempt_count += 1
    record(db, user, card, now, again=state.retried, hint=state.hint > 0)

    db.add(
        StudyAttempt(
            user_id=user.id,
            content_id=card.id,
            track=state.track,
            answered_at=now,
            rating=Rating.again if state.retried else Rating.good,
            hint_used=state.hint > 0,
            typed_answer=state.typed_answer,
        )
    )
    # 문제 숙련도와 별개로, 힌트 없이 한 번에 넘겼을 때만 의미 숙련도를 올린다.
    if card.sense_id and not state.retried and state.hint == 0:
        db.execute(
            insert(SenseProgress)
            .values(user_id=user.id, sense_id=card.sense_id, mastery=1)
            .on_conflict_do_update(
                index_elements=["user_id", "sense_id"],
                set_={"mastery": SenseProgress.mastery + 1},
            )
        )
    state.seen_ids = [*state.seen_ids, card.id]
    db.flush()
    advance(db, user, state, now)
    return study_out(db, user, state, now)


def phrasal_state(db: Db, user: CurrentUser) -> StudyState:
    return locked_state(Track.exam, db, user)


PhrasalState = Annotated[StudyState, Depends(phrasal_state)]


@router.post("/exam/sense")
def show_sense(
    body: s.SenseIn, db: Db, user: CurrentUser, state: PhrasalState, now: Now
) -> s.StudyOut:
    """목록에서 고른 구동사를 보여 준다. 풀던 문제는 그대로 남아 이어서 풀 수 있다."""
    if db.get(Sense, body.sense_id) is None:
        raise HTTPException(404)
    state.current_sense_id = body.sense_id
    state.past_id = None
    return study_out(db, user, state, now)


@router.post("/exam/learned")
def learned_sense(
    body: s.SenseIn, db: Db, user: CurrentUser, state: PhrasalState, now: Now
) -> s.StudyOut:
    """구동사 카드를 다음으로 넘긴다."""
    if state.past_id or state.current_sense_id != body.sense_id:
        raise HTTPException(409, "지금 구동사가 바뀌었습니다.")
    mark_learned(db, user, body.sense_id, now)
    state.current_sense_id = None
    if state.current_id is None:
        db.flush()
        advance(db, user, state, now)
    return study_out(db, user, state, now)
