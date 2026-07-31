"""Работа с базой. Роутеры вызывают эти функции и сами запросов не делают."""

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Presentation, Room, Schedule, User
from app.schemas import PresentationCreate, ScheduleCreate, UserCreate


def get_users_by_ids(db: Session, user_ids: list[int]) -> list[User]:
    """Находит пользователей по списку id. Несуществующие id просто не попадут в результат"""
    if not user_ids:
        return []
    return list(db.scalars(select(User).where(User.id.in_(user_ids))))


def get_presentations(db: Session) -> list[Presentation]:
    """Все доклады без фильтров"""
    return list(db.scalars(select(Presentation)))


def get_presentation(db: Session, presentation_id: int) -> Presentation | None:
    """Доклад по id или None"""
    return db.get(Presentation, presentation_id)


def create_presentation(
    db: Session, data: PresentationCreate, presenters: list[User]
) -> Presentation:
    """Создаёт доклад и сразу привязывает к нему докладчиков"""
    presentation = Presentation(title=data.title, description=data.description)
    presentation.presenters = presenters
    db.add(presentation)
    db.commit()
    db.refresh(presentation)
    return presentation


def update_presentation(
    db: Session, presentation: Presentation, data: PresentationCreate, presenters: list[User]
) -> Presentation:
    """Перезаписывает поля доклада и состав докладчиков"""
    presentation.title = data.title
    presentation.description = data.description
    presentation.presenters = presenters
    db.commit()
    db.refresh(presentation)
    return presentation


def delete_presentation(db: Session, presentation: Presentation) -> None:
    """Удаляет доклад. Связки с докладчиками, слушателями и слот расписания уйдут каскадом"""
    db.delete(presentation)
    db.commit()


def get_rooms(db: Session) -> list[Room]:
    """Все аудитории по алфавиту"""
    return list(db.scalars(select(Room).order_by(Room.name)))


def get_schedule_by_rooms(
    db: Session, room_id: int | None = None, day: date | None = None
) -> list[dict]:
    """
    Расписание, сгруппированное по аудиториям, для GET /schedule.
    room_id и day необязательные фильтры.
    Границы дня считаются по UTC.
    Аудитории без докладов остаются в списке с пустым расписанием.
    """
    rooms_stmt = select(Room).order_by(Room.name)
    if room_id is not None:
        rooms_stmt = rooms_stmt.where(Room.id == room_id)
    rooms = list(db.scalars(rooms_stmt))

    slots_stmt = (
        select(Schedule)
        .options(selectinload(Schedule.presentation).selectinload(Presentation.presenters))
        .order_by(Schedule.start_time)
    )
    if room_id is not None:
        slots_stmt = slots_stmt.where(Schedule.room_id == room_id)
    if day is not None:
        day_start = datetime.combine(day, time.min, tzinfo=timezone.utc)
        slots_stmt = slots_stmt.where(
            Schedule.start_time >= day_start,
            Schedule.start_time < day_start + timedelta(days=1),
        )
    slots = list(db.scalars(slots_stmt))

    # раскладываем слоты по аудиториям
    slots_by_room: dict[int, list[Schedule]] = {}
    for slot in slots:
        slots_by_room.setdefault(slot.room_id, []).append(slot)

    return [
        {
            "id": room.id,
            "name": room.name,
            "capacity": room.capacity,
            "schedules": slots_by_room.get(room.id, []),
        }
        for room in rooms
    ]


def get_room(db: Session, room_id: int) -> Room | None:
    """Аудитория по id или None"""
    return db.get(Room, room_id)


def get_user(db: Session, user_id: int) -> User | None:
    """Пользователь по id или None"""
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    """Пользователь по почте или None. Нужен чтобы не заводить двух с одинаковой почтой"""
    return db.scalars(select(User).where(User.email == email)).first()


def create_user(db: Session, data: UserCreate) -> User:
    """Регистрирует пользователя и возвращает его вместе с присвоенным id"""
    user = User(full_name=data.full_name, email=data.email, role=data.role.value)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def enroll_listener(db: Session, presentation: Presentation, user: User) -> None:
    """Записывает слушателя на доклад"""
    presentation.listeners.append(user)
    db.commit()


def get_schedule_slot(db: Session, schedule_id: int) -> Schedule | None:
    """Слот расписания по id или None"""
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
    """Ставит доклад в расписание. Проверки делает роутер до вызова"""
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
    """Переносит слот на другое время или в другую аудиторию"""
    slot.room_id = data.room_id
    slot.presentation_id = data.presentation_id
    slot.start_time = data.start_time
    slot.end_time = data.end_time
    db.commit()
    db.refresh(slot)
    return slot
