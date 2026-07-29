from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Presentation, Room, Schedule, User
from app.schemas import PresentationCreate, ScheduleCreate


def get_users_by_ids(db: Session, user_ids: list[int]) -> list[User]:
    if not user_ids:
        return []
    return list(db.scalars(select(User).where(User.id.in_(user_ids))))


def get_presentations(db: Session) -> list[Presentation]:
    return list(db.scalars(select(Presentation)))


def get_presentation(db: Session, presentation_id: int) -> Presentation | None:
    return db.get(Presentation, presentation_id)


def create_presentation(
    db: Session, data: PresentationCreate, presenters: list[User]
) -> Presentation:
    presentation = Presentation(title=data.title, description=data.description)
    presentation.presenters = presenters
    db.add(presentation)
    db.commit()
    db.refresh(presentation)
    return presentation


def update_presentation(
    db: Session, presentation: Presentation, data: PresentationCreate, presenters: list[User]
) -> Presentation:
    presentation.title = data.title
    presentation.description = data.description
    presentation.presenters = presenters
    db.commit()
    db.refresh(presentation)
    return presentation


def delete_presentation(db: Session, presentation: Presentation) -> None:
    db.delete(presentation)
    db.commit()


def get_schedule_by_rooms(db: Session) -> list[Room]:
    stmt = (
        select(Room)
        .options(
            selectinload(Room.schedules)
            .selectinload(Schedule.presentation)
            .selectinload(Presentation.presenters)
        )
        .order_by(Room.name)
    )
    return list(db.scalars(stmt))


def get_room(db: Session, room_id: int) -> Room | None:
    return db.get(Room, room_id)


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def register_listener(db: Session, presentation: Presentation, user: User) -> None:
    presentation.listeners.append(user)
    db.commit()


def get_schedule_slot(db: Session, schedule_id: int) -> Schedule | None:
    return db.get(Schedule, schedule_id)


def find_overlapping_schedule(
    db: Session,
    room_id: int,
    start_time: datetime,
    end_time: datetime,
    exclude_id: int | None = None,
) -> Schedule | None:
    """
    Ищет доклад в этой же аудитории, который пересекается с интервалом (start_time, end_time).
    exclude_id нужен при изменении слота, чтобы он не сравнивался сам с собой.
    """
    stmt = select(Schedule).where(
        Schedule.room_id == room_id,
        Schedule.start_time < end_time,
        Schedule.end_time > start_time,
    )
    if exclude_id is not None:
        stmt = stmt.where(Schedule.id != exclude_id)
    return db.scalars(stmt).first()


def create_schedule(db: Session, data: ScheduleCreate) -> Schedule:
    slot = Schedule(
        room_id=data.room_id,
        presentation_id=data.presentation_id,
        start_time=data.start_time,
        end_time=data.end_time,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


def update_schedule(db: Session, slot: Schedule, data: ScheduleCreate) -> Schedule:
    slot.room_id = data.room_id
    slot.presentation_id = data.presentation_id
    slot.start_time = data.start_time
    slot.end_time = data.end_time
    db.commit()
    db.refresh(slot)
    return slot
