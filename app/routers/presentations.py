"""CRUD докладов. Всё доступно только докладчику и только для его собственных докладов."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.auth import get_current_presenter
from app.database import get_db
from app.models import Presentation, User
from app.schemas import PresentationCreate, PresentationRead

router = APIRouter(prefix="/presentations", tags=["presentations"])


def get_presenters_or_400(db: Session, presenter_ids: list[int]) -> list[User]:
    """Поиск соавторов по id. Возвращает 404 если хотя бы одного нет в базе """
    presenters = services.get_users_by_ids(db, presenter_ids)
    if len(presenters) != len(set(presenter_ids)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Некоторые докладчики не найдены")
    return presenters


def get_own_presentation_or_404(db: Session, presentation_id: int, current: User) -> Presentation:
    """Поиск доклада и проверка что текущий пользователь один из его докладчиков"""
    presentation = services.get_presentation(db, presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

    if current not in presentation.presenters:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доклад принадлежит другому докладчику")

    return presentation


@router.get("", response_model=list[PresentationRead])
def list_presentations(current: User = Depends(get_current_presenter)):
    """Возвращает все доклады текущего докладчика"""
    return current.presentations


@router.get("/{presentation_id}", response_model=PresentationRead)
def get_presentation(
    presentation_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_presenter),
):
    """Возвращает свой доклад по иднетификатору. Чужой отдаст 403"""
    return get_own_presentation_or_404(db, presentation_id, current)


@router.post("", response_model=PresentationRead, status_code=status.HTTP_201_CREATED)
def create_presentation(
    data: PresentationCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_presenter),
):
    """Создаёт доклад. Автор попадает в докладчики автоматически, в presenter_ids только соавторы"""
    presenters = get_presenters_or_400(db, data.presenter_ids)
    if current not in presenters:
        presenters.append(current)

    return services.create_presentation(db, data, presenters)


@router.put("/{presentation_id}", response_model=PresentationRead)
def update_presentation(
    presentation_id: int,
    data: PresentationCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_presenter),
):
    """Обновляет свой доклад. Себя из состава докладчиков выкинуть нельзя"""
    presentation = get_own_presentation_or_404(db, presentation_id, current)

    presenters = get_presenters_or_400(db, data.presenter_ids)
    if current not in presenters:
        presenters.append(current)

    return services.update_presentation(db, presentation, data, presenters)


@router.delete("/{presentation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_presentation(
    presentation_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_presenter),
):
    """Удаляет свой доклад вместе с его слотом в расписании и регистрациями"""
    presentation = get_own_presentation_or_404(db, presentation_id, current)
    services.delete_presentation(db, presentation)
