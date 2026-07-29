from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.auth import get_current_listener
from app.database import get_db
from app.models import User
from app.schemas import RegistrationCreate, RegistrationRead, UserRead

router = APIRouter(prefix="/registrations", tags=["registrations"])


@router.post("", response_model=RegistrationRead, status_code=status.HTTP_201_CREATED)
def register(
    data: RegistrationCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_listener),
):
    """Записаться на доклад. Доступно только слушателям."""
    presentation = services.get_presentation(db, data.presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

    if current in presentation.listeners:
        raise HTTPException(status.HTTP_409_CONFLICT, "Слушатель уже записан на этот доклад")

    services.register_listener(db, presentation, current)
    return RegistrationRead(user_id=current.id, presentation_id=presentation.id)


@router.get("", response_model=list[UserRead])
def list_listeners(presentation_id: int, db: Session = Depends(get_db)):
    """Кто записан на доклад."""
    presentation = services.get_presentation(db, presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

    return presentation.listeners
