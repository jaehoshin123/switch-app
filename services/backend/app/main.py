from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app import account, home, library, study
from app.account import Db
from app.config import settings

app = FastAPI(title="Switch API")
app.include_router(account.router)
app.include_router(study.router)
app.include_router(library.router)
app.include_router(home.router)
# 문제에 쓰는 그림. 웹과 모바일이 함께 쓴다.
app.mount(study.MEDIA_URL, StaticFiles(directory=Path(__file__).parent.parent / "media"))


@app.get("/api/health")
def health(db: Db) -> dict[str, str]:
    """ai는 채점에 쓸 키가 들어 있는지만 알려 준다."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "ai": "on" if settings.llm_api_key.strip() else "no key"}
