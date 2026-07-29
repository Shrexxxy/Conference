from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import presentations, registrations, schedule

app = FastAPI(title="Conference API")

app.include_router(presentations.router)
app.include_router(schedule.router)
app.include_router(registrations.router)


@app.get("/health")
def health():
    """Проверка, что приложение живо."""
    return {"status": "ok"}


@app.get("/db-check")
def db_check(db: Session = Depends(get_db)):
    """Чек доступа бд"""
    db.execute(text("SELECT 1"))
    return {"database": "ok"}
