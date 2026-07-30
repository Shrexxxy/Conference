"""Запись слушателей на доклады."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.auth import get_current_listener
from app.database import get_db
from app.models import User
from app.schemas import EnrollmentCreate, EnrollmentRead, UserRead

router = APIRouter(prefix="/enrollments", tags=["enrollments"])


@router.post("", response_model=EnrollmentRead, status_code=status.HTTP_201_CREATED)
def enroll(
    data: EnrollmentCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_listener),
):
    """Записаться на доклад. Только для слушателей, записывается тот, чей id в X-User-Id"""
    presentation = services.get_presentation(db, data.presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

    if current in presentation.listeners:
        raise HTTPException(status.HTTP_409_CONFLICT, "Слушатель уже записан на этот доклад")

    services.enroll_listener(db, presentation, current)
    return EnrollmentRead(user_id=current.id, presentation_id=presentation.id)


@router.get("", response_model=list[UserRead])
def list_listeners(presentation_id: int, db: Session = Depends(get_db)):
    """Кто записан на доклад. Доступно всем"""
    presentation = services.get_presentation(db, presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

    return presentation.listeners
