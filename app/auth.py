from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.models import User, UserRole


def get_current_user(
    x_user_id: int = Header(description="id пользователя, от чьего имени идёт запрос"),
    db: Session = Depends(get_db),
) -> User:
    """Упрощённая идентификация: пользователь передаёт свой id в заголовке X-User-Id."""
    user = services.get_user(db, x_user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Неизвестный пользователь")
    return user


def get_current_presenter(user: User = Depends(get_current_user)) -> User:
    """Тот же пользователь, но только если он докладчик"""
    if user.role != UserRole.presenter.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Действие доступно только докладчику")
    return user


def get_current_listener(user: User = Depends(get_current_user)) -> User:
    """Тот же пользователь, но только если он слушатель"""
    if user.role != UserRole.listener.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Действие доступно только слушателю")
    return user
