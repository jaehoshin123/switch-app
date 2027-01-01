from fastapi import FastAPI
from sqlalchemy import text

from app import account, library, study
from app.account import Db

app = FastAPI(title="Switch API")
app.include_router(account.router)
app.include_router(study.router)
app.include_router(library.router)


@app.get("/api/health")
def health(db: Db) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
