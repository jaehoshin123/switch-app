"""가입, 로그인, 사용자 식별

학습은 로그인해야 할 수 있다. 전에 로그인 없이 쓰던 브라우저에는 이름 없는 사용자가 남아 있고,
거기서 가입하면 그 사용자에 계정 정보를 채워 기록이 그대로 이어진다.
"""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, HTTPException, Response
from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import limits, mail
from app import schemas as s
from app.config import settings
from app.db import get_db
from app.limits import ClientIp
from app.models import LoginSession, PasswordReset, SenseProgress, StudyAttempt, User

COOKIE = "switch_session"
SESSION_DAYS = 90
RESET_CODE_LIFE = timedelta(minutes=10)
RESET_RESEND_AFTER = timedelta(minutes=1)
RESET_MAX_ATTEMPTS = 5
QUARTER, HOUR = timedelta(minutes=15), timedelta(hours=1)
hasher = PasswordHasher()
# 없는 아이디도 똑같이 검사해서, 걸린 시간으로 아이디가 있는지 알 수 없게 한다.
DUMMY_HASH = hasher.hash(secrets.token_hex())

router = APIRouter(prefix="/api/account", tags=["account"])


def get_now() -> datetime:
    return datetime.now(UTC)


# scope="function": 응답을 보내기 전에 저장을 끝낸다. 바로 이어진 요청이 옛 값을 읽지 않는다.
Db = Annotated[Session, Depends(get_db, scope="function")]
Now = Annotated[datetime, Depends(get_now)]
Token = Annotated[str | None, Cookie(alias=COOKIE)]


def token_hash(token: str) -> str:
    """DB가 새어 나가도 로그인에 쓸 수 없도록 쿠키 값은 해시로만 저장한다."""
    return hashlib.sha256(token.encode()).hexdigest()


def session_user(db: Db, now: Now, token: Token = None) -> User | None:
    if token is None:
        return None
    return db.scalar(
        select(User)
        .join(LoginSession)
        .where(LoginSession.token_hash == token_hash(token), LoginSession.expires_at > now)
    )


SessionUser = Annotated[User | None, Depends(session_user)]


def start_session(db: Session, response: Response, user: User, now: datetime) -> None:
    token = secrets.token_urlsafe(32)
    lifetime = timedelta(days=SESSION_DAYS)
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= now))
    db.add(LoginSession(token_hash=token_hash(token), user_id=user.id, expires_at=now + lifetime))
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )


def end_session(db: Session, token: str | None) -> None:
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash(token)))


def new_user(db: Session) -> User:
    user = User(timezone=settings.default_timezone)
    db.add(user)
    db.flush()
    return user


def current_user(user: SessionUser) -> User:
    """학습 기록의 주인"""
    if user is None or user.username is None:
        raise HTTPException(401, "로그인해 주세요.")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def account_out(db: Session, user: User | None) -> s.AccountOut:
    def count(column, *conditions) -> int:
        return user and db.scalar(
            select(func.count(column.distinct())).where(
                column.class_.user_id == user.id, *conditions
            )
        )

    return s.AccountOut(
        profile=s.ProfileOut.model_validate(user) if user and user.username else None,
        answered=count(StudyAttempt.content_id) or 0,
        learned=count(SenseProgress.sense_id, SenseProgress.learned_at.is_not(None)) or 0,
    )


@router.get("")
def read(db: Db, user: SessionUser) -> s.AccountOut:
    return account_out(db, user)


@router.post("/signup", status_code=201)
def signup(
    body: s.SignupIn,
    response: Response,
    db: Db,
    user: SessionUser,
    now: Now,
    ip: ClientIp,
    token: Token = None,
) -> s.AccountOut:
    limits.check("signup", ip, 10, HOUR)
    if user and user.username:
        raise HTTPException(409, "이미 로그인되어 있어요.")
    taken = db.scalars(
        select(User).where((User.username == body.username) | (User.email == body.email))
    ).first()
    if taken:
        field = "아이디" if taken.username == body.username else "이메일"
        raise HTTPException(409, f"이미 쓰고 있는 {field}예요.")
    user = user or new_user(db)
    user.name = body.name
    user.email = body.email
    user.username = body.username
    user.password_hash = hasher.hash(body.password)
    try:
        db.flush()
    except IntegrityError:
        # 같은 아이디로 동시에 가입한 경우
        raise HTTPException(409, "이미 쓰고 있는 아이디나 이메일이에요.") from None
    end_session(db, token)
    start_session(db, response, user, now)
    db.flush()
    return account_out(db, user)


@router.post("/login")
def login(
    body: s.LoginIn, response: Response, db: Db, now: Now, ip: ClientIp, token: Token = None
) -> s.AccountOut:
    limits.check("login-ip", ip, 30, QUARTER)
    limits.check("login-name", body.username, 20, QUARTER)
    user = db.scalar(select(User).where(User.username == body.username))
    try:
        hasher.verify(user.password_hash if user else DUMMY_HASH, body.password)
    except VerifyMismatchError:
        user = None
    if user is None:
        raise HTTPException(401, "아이디나 비밀번호가 맞지 않아요.")
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(body.password)
    end_session(db, token)
    start_session(db, response, user, now)
    db.flush()
    return account_out(db, user)


@router.post("/logout", status_code=204)
def logout(response: Response, db: Db, token: Token = None) -> None:
    end_session(db, token)
    response.delete_cookie(COOKIE, httponly=True, samesite="lax", secure=settings.cookie_secure)


@router.post("/password/forgot", status_code=204)
def forgot_password(
    body: s.ForgotIn, tasks: BackgroundTasks, db: Db, now: Now, ip: ClientIp
) -> None:
    """인증번호를 메일로 보낸다. 가입한 이메일인지 알 수 없도록 응답은 언제나 같다."""
    if not settings.smtp_host:
        raise HTTPException(400, "지금은 메일을 보낼 수 없어요. 관리자에게 문의해 주세요.")
    limits.check("forgot", ip, 10, HOUR)
    code = f"{secrets.randbelow(10**8):08}"
    code_hash = hasher.hash(code)
    user = db.scalar(select(User).where(User.email == body.email).with_for_update())
    if user is None:
        return
    reset = db.get(PasswordReset, user.id)
    if reset and now < reset.sent_at + RESET_RESEND_AFTER:
        return
    db.merge(PasswordReset(user_id=user.id, code_hash=code_hash, attempts=0, sent_at=now))
    tasks.add_task(
        mail.send,
        user.email,
        "[Switch] 비밀번호 인증번호",
        f"{user.name}님, 안녕하세요.\n\n"
        f"인증번호: {code}\n"
        f"아이디: {user.username}\n\n"
        "10분 안에 Switch 화면에 인증번호를 넣고 새 비밀번호를 정해 주세요.\n"
        "직접 요청하지 않았다면 이 메일을 무시하세요. 비밀번호는 바뀌지 않습니다.\n",
    )


@router.post("/password/reset", status_code=204, responses={400: {}})
def reset_password(body: s.ResetIn, db: Db, now: Now, ip: ClientIp) -> Response:
    limits.check("reset", ip, 30, HOUR)
    user = db.scalar(select(User).where(User.email == body.email).with_for_update())
    reset = db.get(PasswordReset, user.id) if user else None
    if reset and (now >= reset.sent_at + RESET_CODE_LIFE or reset.attempts >= RESET_MAX_ATTEMPTS):
        reset = None
    try:
        hasher.verify(reset.code_hash if reset else DUMMY_HASH, body.code)
    except VerifyMismatchError:
        if reset:
            reset.attempts += 1
        # 예외를 던지면 틀린 횟수까지 되돌아가므로 응답을 돌려준다.
        return JSONResponse(
            {"detail": "인증번호가 맞지 않거나 시간이 지났어요. 다시 확인하거나 새로 받아 주세요."},
            status_code=400,
        )
    user.password_hash = hasher.hash(body.password)
    db.delete(reset)
    # 다른 사람이 쓰고 있었을 수 있으니 모든 기기에서 로그아웃한다.
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    return Response(status_code=204)
