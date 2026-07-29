from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import RoomScheduleRead, ScheduleCreate, ScheduleRead

router = APIRouter(prefix="/schedule", tags=["schedule"])


def check_slot_or_raise(db: Session, data: ScheduleCreate, exclude_id: int | None = None) -> None:
    """Проверяет, что аудитория и доклад существуют, а время в аудитории свободно."""
    if services.get_room(db, data.room_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Аудитория не найдена")

    presentation = services.get_presentation(db, data.presentation_id)
    if presentation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Доклад не найден")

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
def get_schedule(db: Session = Depends(get_db)):
    return services.get_schedule_by_rooms(db)


@router.post("", response_model=ScheduleRead, status_code=status.HTTP_201_CREATED)
def create_schedule(data: ScheduleCreate, db: Session = Depends(get_db)):
    check_slot_or_raise(db, data)
    return services.create_schedule(db, data)


@router.put("/{schedule_id}", response_model=ScheduleRead)
def update_schedule(schedule_id: int, data: ScheduleCreate, db: Session = Depends(get_db)):
    slot = services.get_schedule_slot(db, schedule_id)
    if slot is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Слот расписания не найден")

    check_slot_or_raise(db, data, exclude_id=schedule_id)
    return services.update_schedule(db, slot, data)
