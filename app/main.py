from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import enrollments, presentations, registrations, rooms, schedule
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_if_empty()
    yield


app = FastAPI(title="Conference API", lifespan=lifespan)

app.include_router(registrations.router)
app.include_router(presentations.router)
app.include_router(schedule.router)
app.include_router(rooms.router)
app.include_router(enrollments.router)


@app.get("/health")
def health():
    """Проверка, что приложение живо."""
    return {"status": "ok"}


@app.get("/db-check")
def db_check(db: Session = Depends(get_db)):
    """Чек доступа бд"""
    db.execute(text("SELECT 1"))
    return {"database": "ok"}
