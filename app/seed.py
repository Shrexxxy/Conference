from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Presentation, Room, Schedule, User, UserRole

MSK = timezone(timedelta(hours=3))
CONFERENCE_DAY = datetime(2026, 9, 1, tzinfo=MSK)


def slot_time(hour: int, minute: int = 0) -> datetime:
    return CONFERENCE_DAY + timedelta(hours=hour, minutes=minute)


def seed_if_empty() -> None:
    """Наполняет базу тестовыми данными если база пустая"""
    db = SessionLocal()
    try:
        if db.scalar(select(User).limit(1)) is not None:
            return

        room_101 = Room(name="Аудитория 101", capacity=50)
        room_202 = Room(name="Аудитория 202", capacity=30)
        room_303 = Room(name="Аудитория 303", capacity=100)

        ivan = User(full_name="Иван Петров", email="ivan@example.com", role=UserRole.presenter.value)
        maria = User(
            full_name="Мария Смирнова", email="maria@example.com", role=UserRole.presenter.value
        )
        petr = User(full_name="Пётр Сидоров", email="petr@example.com", role=UserRole.listener.value)
        anna = User(full_name="Анна Кузнецова", email="anna@example.com", role=UserRole.listener.value)

        fastapi_talk = Presentation(
            title="Введение в FastAPI",
            description="Зачем нужен и как начать",
            presenters=[ivan],
        )
        sqlalchemy_talk = Presentation(
            title="SQLAlchemy 2.0 на практике",
            description="Модели, связи и типичные ошибки",
            presenters=[ivan, maria],
        )
        alembic_talk = Presentation(
            title="Alembic: миграции без боли",
            description=None,
            presenters=[maria],
        )

        # Пётр уже записан на первый доклад
        fastapi_talk.listeners = [petr]

        db.add_all(
            [
                room_101,
                room_202,
                room_303,
                anna,
                Schedule(
                    room=room_101,
                    presentation=fastapi_talk,
                    start_time=slot_time(10),
                    end_time=slot_time(11),
                ),
                Schedule(
                    room=room_101,
                    presentation=sqlalchemy_talk,
                    start_time=slot_time(11),
                    end_time=slot_time(12),
                ),
                Schedule(
                    room=room_202,
                    presentation=alembic_talk,
                    start_time=slot_time(10, 30),
                    end_time=slot_time(11, 30),
                ),
            ]
        )
        db.commit()

        print("Тестовые данные созданы:")
        for user in [ivan, maria, petr, anna]:
            print(f"  X-User-Id={user.id} — {user.full_name} ({user.role})")
    finally:
        db.close()
