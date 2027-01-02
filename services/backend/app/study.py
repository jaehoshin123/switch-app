"""네 가지 연습(영단어, 문장, 구동사, 이미지)의 학습 흐름"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import grader, phrasal
from app import phrasal_study as ps
from app import schemas as s
from app.account import CurrentUser, Db, Now
from app.library import mark_learned, sense_out
from app.models import (
    ContentItem,
    ContentProgress,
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
from app.scheduler import (
    SERVED,
    advance,
    filtered,
    is_due,
    is_fresh,
    local_day,
    local_midnight,
    record,
    serve,
)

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
    if state.past_id or state.current_id != card_id:
        raise HTTPException(409, "지금 문제가 바뀌었습니다.")
    return db.get_one(ContentItem, card_id)


def past_attempts(user: User, state: StudyState, now: datetime):
    """이 탭에서 푼 기록. 내려간 문제는 빼고, 구동사 시험은 오늘 것만 본다."""
    query = (
        select(StudyAttempt)
        .join(ContentItem)
        .where(
            StudyAttempt.user_id == user.id,
            StudyAttempt.track == state.track,
            ContentItem.review_status.in_(SERVED),
        )
    )
    if state.track == Track.exam:
        today = local_midnight(user, local_day(user, now))
        query = query.where(StudyAttempt.answered_at >= today)
    return query


def previous_attempt(
    db: Session, user: User, state: StudyState, now: datetime
) -> StudyAttempt | None:
    query = past_attempts(user, state, now).order_by(StudyAttempt.id.desc()).limit(1)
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


def image_out(card: ContentItem) -> s.ImageOut | None:
    if card.image is None:
        return None
    return s.ImageOut(src=f"{MEDIA_URL}/{card.image.storage_key}", alt=card.image.alt_text)


def card_out(
    db: Session,
    user: User,
    state: StudyState,
    card: ContentItem,
    past: StudyAttempt | None,
) -> s.CardOut:
    verb = card.sense.verb.lemma if card.sense else None
    answer = None
    if past or state.revealed:
        answers = card.answers
        shown = past or state
        target = card.sense and s.TargetOut(
            verb=verb,
            meaning=card.sense.meaning,
            form=card.usage_form,
            used=[phrasal.uses(verb, x) for x in answers],
        )
        answer = s.AnswerOut(
            answers=answers,
            typed=shown.typed_answer,
            correct=shown.correct,
            corrected=shown.corrected,
            note=shown.note,
            target=target,
        )
    return s.CardOut(
        id=card.id,
        prompt=card.prompt,
        image=image_out(card),
        favorite=db.get(Favorite, (user.id, card.id)) is not None,
        hint=None if past else verb and {0: None, 1: f"{verb[0]}…"}.get(state.hint, verb),
        hint_level=0 if past else state.hint,
        learned_verbs=learned_verbs(db, user, card) if card.sense else [],
        answer=answer,
        past=past is not None,
        seen=past is not None or db.get(ContentProgress, (user.id, card.id)) is not None,
    )


def next_sense(db: Session, user: User, state: StudyState, now: datetime) -> None:
    """다음 학습 카드를 놓는다."""
    db.flush()
    picked = ps.pick_card(db, user, state, now)
    state.current_sense_id = picked and picked.id
    state.past_sense = False


def start_over(db: Session, user: User, state: StudyState, now: datetime) -> None:
    """필터가 바뀌었을 때처럼 처음부터 다시 고른다. 보던 시험은 그대로 둔다."""
    state.seen_ids = []
    db.flush()
    (next_sense if state.track == Track.exam else advance)(db, user, state, now)


def settle_exam(db: Session, user: User, state: StudyState) -> None:
    """지금 시험 문제가 아직 풀 것이면 그대로 두고, 아니면 남은 것에서 고른다."""
    card = db.get(ContentItem, state.current_id) if state.current_id else None
    if card and ps.is_waiting(db, user, card):
        return
    question = ps.pick_question(db, user)
    if card or question:
        serve(state, question)


def study_out(db: Session, user: User, state: StudyState, now: datetime) -> s.StudyOut:
    db.flush()
    exam = state.track == Track.exam
    if exam:
        settle_exam(db, user, state)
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
    if state.current_sense_id:
        sense = db.get_one(Sense, state.current_sense_id)
        progress = db.get(SenseProgress, (user.id, sense.id))
        sense = sense_out(
            sense,
            learned=bool(progress and progress.learned_at),
            favorite=db.get(SenseFavorite, (user.id, sense.id)) is not None,
        )
    plan = today_plans(db, user, now)[state.track]
    today = local_day(user, now)
    if exam:
        done, target = ps.today_cards(db, user, now, plan.target)
        fresh_count = ps.size(db, ps.fresh_cards(state, user))
        due_count = ps.size(db, ps.due_cards(state, user, now))
        tested, total = ps.exam_progress(db, user, now)
    else:
        done = done_by_day(db, user, today, today).get((today, state.track), 0)
        target = plan.target
        fresh_count = count(is_fresh(user))
        due = pool.where(is_due(user, now)).with_only_columns(ContentItem.id)
        due_count = db.scalar(
            select(func.count(ContentItem.expression_group.distinct())).where(
                ContentItem.id.in_(due)
            )
        )
    return s.StudyOut(
        card=card and card_out(db, user, state, card, past),
        sense=sense,
        has_previous=previous_attempt(db, user, state, now) is not None,
        has_previous_sense=exam and ps.neighbor(db, user, state, now, forward=False) is not None,
        exam=s.ExamOut(done=tested, total=total) if exam else None,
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
        today=done,
        target=target,
        reviews=plan.reviews,
        carried=plan.carried,
        fresh_count=fresh_count,
        due_count=due_count,
        total=db.scalar(select(func.count()).select_from(ContentItem).where(*served)),
        seen_count=len(state.seen_ids),
        topics=options(ContentItem.topic),
        patterns=options(ContentItem.pattern),
        last_typed=bool(last_typed),
    )


@router.get("/{track}")
def read(db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """지금 문제를 돌려준다. 문제가 없을 때만 새로 고른다."""
    if state.track == Track.exam:
        if state.current_sense_id is None:
            next_sense(db, user, state, now)
        return study_out(db, user, state, now)
    card = db.get(ContentItem, state.current_id) if state.current_id else None
    if card is None or card.review_status not in SERVED:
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
        start_over(db, user, state, now)
    return study_out(db, user, state, now)


@router.post("/{track}/restart")
def restart(db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """전체 랜덤·즐겨찾기를 처음부터 다시 푼다."""
    start_over(db, user, state, now)
    return study_out(db, user, state, now)


@router.post("/{track}/hint")
def hint(body: s.CardIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    card = current_card(db, state, body.card_id)
    if card.sense_id and not state.revealed:
        state.hint = min(state.hint + 1, 2)
    return study_out(db, user, state, now)


@router.post("/{track}/reveal")
def reveal(body: s.RevealIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """쓴 답을 채점하고 정답을 보여 준다."""
    card = current_card(db, state, body.card_id)
    if not state.revealed:
        state.revealed = True
        state.typed_answer = body.typed.strip() or None
        if verdict := grader.grade(card, state.typed_answer, user.id):
            state.correct = verdict.correct
            state.corrected = None if verdict.correct else verdict.corrected.strip() or None
            state.note = verdict.note.strip() or None
    return study_out(db, user, state, now)


@router.post("/{track}/retry")
def retry(body: s.CardIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """정답을 보기 전으로 돌아가 같은 문제를 다시 푼다. 기록에는 처음 채점한 결과가 남는다."""
    current_card(db, state, body.card_id)
    if state.revealed:
        if state.first_try is None and state.correct is not None:
            state.first_try = {
                "typed_answer": state.typed_answer,
                "correct": state.correct,
                "corrected": state.corrected,
                "note": state.note,
                "hint": state.hint,
            }
        state.revealed = False
        state.hint = 0
        state.typed_answer = state.correct = state.corrected = state.note = None
    return study_out(db, user, state, now)


@router.post("/{track}/previous")
def previous(db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """지난 문제를 정답과 함께 다시 보여 준다. 더 없으면 그대로 둔다."""
    if attempt := previous_attempt(db, user, state, now):
        state.past_id = attempt.id
    return study_out(db, user, state, now)


@router.post("/{track}/next")
def next_card(body: s.CardIn, db: Db, user: CurrentUser, state: State, now: Now) -> s.StudyOut:
    """지난 문제를 보고 있으면 한 칸 앞으로 가고, 아니면 푼 것으로 기록하고 새 문제를 낸다."""
    if state.past_id is not None:
        if db.get_one(StudyAttempt, state.past_id).content_id != body.card_id:
            raise HTTPException(409, "지금 문제가 바뀌었습니다.")
        state.past_id = db.scalar(
            past_attempts(user, state, now)
            .where(StudyAttempt.id > state.past_id)
            .order_by(StudyAttempt.id)
            .with_only_columns(StudyAttempt.id)
            .limit(1)
        )
        return study_out(db, user, state, now)

    card = current_card(db, state, body.card_id)
    if not state.revealed:
        raise HTTPException(409, "정답을 확인한 뒤에 넘어갈 수 있습니다.")
    result = state.first_try or {
        "typed_answer": state.typed_answer,
        "correct": state.correct,
        "corrected": state.corrected,
        "note": state.note,
        "hint": state.hint,
    }
    correct, hint = result["correct"], result["hint"] > 0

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
    # 채점하지 못한 답은 맞았는지 모르니 틀린 것처럼 내일 다시 낸다.
    record(db, user, card, now, again=not correct, hint=hint)

    db.add(
        StudyAttempt(
            user_id=user.id,
            content_id=card.id,
            track=state.track,
            answered_at=now,
            rating=None if correct is None else Rating.good if correct else Rating.again,
            hint_used=hint,
            typed_answer=result["typed_answer"],
            correct=correct,
            corrected=result["corrected"],
            note=result["note"],
        )
    )
    # 문제 숙련도와 별개로, 힌트 없이 맞혔을 때만 의미 숙련도를 올린다.
    if card.sense_id and correct and not hint:
        db.execute(
            insert(SenseProgress)
            .values(user_id=user.id, sense_id=card.sense_id, mastery=1)
            .on_conflict_do_update(
                index_elements=["user_id", "sense_id"],
                set_={"mastery": SenseProgress.mastery + 1},
            )
        )
    if state.track == Track.exam:
        serve(state, None)
    else:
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
    """목록에서 고른 구동사를 보여 준다."""
    if db.get(Sense, body.sense_id) is None:
        raise HTTPException(404)
    state.current_sense_id = body.sense_id
    state.past_sense = False
    return study_out(db, user, state, now)


@router.post("/exam/previous-sense")
def previous_sense(db: Db, user: CurrentUser, state: PhrasalState, now: Now) -> s.StudyOut:
    """오늘 본 카드를 거꾸로 다시 보여 준다. 더 없으면 그대로 둔다."""
    if sense_id := ps.neighbor(db, user, state, now, forward=False):
        state.current_sense_id = sense_id
        state.past_sense = True
    return study_out(db, user, state, now)


@router.post("/exam/learned")
def learned_sense(
    body: s.SenseIn, db: Db, user: CurrentUser, state: PhrasalState, now: Now
) -> s.StudyOut:
    """카드를 다음으로 넘긴다. 학습한 구동사는 시험에 나온다."""
    if state.current_sense_id != body.sense_id:
        raise HTTPException(409, "지금 구동사가 바뀌었습니다.")
    if state.past_sense:
        if sense_id := ps.neighbor(db, user, state, now, forward=True):
            state.current_sense_id = sense_id
            return study_out(db, user, state, now)
    else:
        mark_learned(db, user, body.sense_id, now)
        state.seen_ids = [*state.seen_ids, body.sense_id]
    next_sense(db, user, state, now)
    return study_out(db, user, state, now)
