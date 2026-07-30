"""Регистрация пользователей на конференции."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import UserCreate, UserRead

router = APIRouter(prefix="/registrations", tags=["registrations"])


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register_user(data: UserCreate, db: Session = Depends(get_db)):
    """
    Регистрирует пользователя: ФИО, почта и роль.
    В ответе приходит id пользователя, который нужно передавать в заголовке X-User-Id в остальных запросах.
    """
    if services.get_user_by_email(db, data.email) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Пользователь с такой почтой уже зарегистрирован"
        )

    return services.create_user(db, data)
