"""Аудитории конференции."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import RoomRead

router = APIRouter(prefix="/rooms", tags=["rooms"])


@router.get("", response_model=list[RoomRead])
def list_rooms(db: Session = Depends(get_db)):
    """Список аудиторий. Доступно всем"""
    return services.get_rooms(db)
