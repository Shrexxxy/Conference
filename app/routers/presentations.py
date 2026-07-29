from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import PresentationCreate, PresentationRead

router = APIRouter(prefix="/presentations", tags=["presentations"])


def get_presenters_or_400(db: Session, presenter_ids: list[int]) -> list:
    presenters = services.get_users_by_ids(db, presenter_ids)
    if len(presenters) != len(set(presenter_ids)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Некоторые докладчики не найдены")
    return presenters


@router.get("", response_model=list[PresentationRead])
def list_presentations(db: Session = Depends(get_db)):
    return services.get_presentations(db)


@router.get("/{presentation_id}", response_model=PresentationRead)
def get_presentation(presentation_id: int, db: Session = Depends(get_db)):
    presentation = services.get_presentation(db, presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")
    return presentation


@router.post("", response_model=PresentationRead, status_code=status.HTTP_201_CREATED)
def create_presentation(data: PresentationCreate, db: Session = Depends(get_db)):
    presenters = get_presenters_or_400(db, data.presenter_ids)
    return services.create_presentation(db, data, presenters)


@router.put("/{presentation_id}", response_model=PresentationRead)
def update_presentation(
    presentation_id: int, data: PresentationCreate, db: Session = Depends(get_db)
):
    presentation = services.get_presentation(db, presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

    presenters = get_presenters_or_400(db, data.presenter_ids)
    return services.update_presentation(db, presentation, data, presenters)


@router.delete("/{presentation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_presentation(presentation_id: int, db: Session = Depends(get_db)):
    presentation = services.get_presentation(db, presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

    services.delete_presentation(db, presentation)
