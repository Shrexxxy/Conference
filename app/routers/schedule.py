"""Расписание: публичный просмотр и постановка своих докладов в свободное время."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.auth import get_current_presenter
from app.database import get_db
from app.models import User
from app.schemas import RoomScheduleRead, ScheduleCreate, ScheduleRead

router = APIRouter(prefix="/schedule", tags=["schedule"])


def check_slot_or_raise(
    db: Session, data: ScheduleCreate, current: User, exclude_id: int | None = None
) -> None:
    """
    Общие проверки перед записью в расписание: аудитория и доклад существуют,
    доклад принадлежит текущему докладчику, он ещё не в расписании,
    а время в аудитории свободно.
    """
    if services.get_room(db, data.room_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Аудитория не найдена")

    presentation = services.get_presentation(db, data.presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

    if current not in presentation.presenters:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Доклад принадлежит другому докладчику")

    if presentation.schedule is not None and presentation.schedule.id != exclude_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Доклад уже стоит в расписании")

    conflict = services.find_overlapping_schedule(
        db, data.room_id, data.start_time, data.end_time, exclude_id
    )
    if conflict is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Аудитория занята с {conflict.start_time.isoformat()} "
            f"по {conflict.end_time.isoformat()}",
        )


@router.get("", response_model=list[RoomScheduleRead])
def get_schedule(
    room_id: int | None = None,
    day: date | None = None,
    db: Session = Depends(get_db),
):
    """
    Расписание по аудиториям. Доступно всем.
    room_id показать одну аудиторию.
    day только доклады за этот день (границы по UTC).
    """
    if room_id is not None and services.get_room(db, room_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Аудитория не найдена")

    return services.get_schedule_by_rooms(db, room_id=room_id, day=day)


@router.post("", response_model=ScheduleRead, status_code=status.HTTP_201_CREATED)
def create_schedule(
    data: ScheduleCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_presenter),
):
    """Ставит свой доклад в аудиторию на время. 409 если время занято"""
    check_slot_or_raise(db, data, current)
    return services.create_schedule(db, data)


@router.put("/{schedule_id}", response_model=ScheduleRead)
def update_schedule(
    schedule_id: int,
    data: ScheduleCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_presenter),
):
    """Переносит слот. exclude_id не даёт слоту конфликтовать с самим собой"""
    slot = services.get_schedule_slot(db, schedule_id)
    if slot is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Слот расписания не найден")

    check_slot_or_raise(db, data, current, exclude_id=schedule_id)
    return services.update_schedule(db, slot, data)
