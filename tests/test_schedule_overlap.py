from datetime import datetime, timedelta, timezone

from app import services
from app.models import Presentation, Room
from app.schemas import ScheduleCreate

MSK = timezone(timedelta(hours=3))


def make_room_and_presentations(db, count=2):
    """Готовит аудиторию и несколько докладов для теста."""
    room = Room(name="Аудитория для теста", capacity=10)
    presentations = [Presentation(title=f"Доклад {i}") for i in range(count)]
    db.add(room)
    db.add_all(presentations)
    db.flush()
    return room, presentations


def test_slot_created_when_time_is_free(db):
    """Слот создаётся в свободное время"""
    room, (presentation, _) = make_room_and_presentations(db)
    start = datetime(2026, 8, 1, 10, 0, tzinfo=MSK)

    data = ScheduleCreate(
        room_id=room.id,
        presentation_id=presentation.id,
        start_time=start,
        end_time=start + timedelta(hours=1),
    )
    conflict = services.find_overlapping_schedule(db, data.room_id, data.start_time, data.end_time)
    assert conflict is None

    slot = services.create_schedule(db, data)
    assert slot.id is not None


def test_overlapping_slot_is_found(db):
    """Пересечение если второй доклад в то же время в той же аудитории """
    room, (first, second) = make_room_and_presentations(db)
    start = datetime(2026, 8, 1, 10, 0, tzinfo=MSK)

    services.create_schedule(
        db,
        ScheduleCreate(
            room_id=room.id,
            presentation_id=first.id,
            start_time=start,
            end_time=start + timedelta(hours=1),
        ),
    )

    conflict = services.find_overlapping_schedule(
        db,
        room_id=room.id,
        start_time=start + timedelta(minutes=30),
        end_time=start + timedelta(minutes=90),
    )
    assert conflict is not None
    assert conflict.presentation_id == first.id


def test_slot_does_not_conflict_with_itself(db):
    """При изменении слот не должен конфликтовать сам с собой."""
    room, (presentation, _) = make_room_and_presentations(db)
    start = datetime(2026, 8, 1, 10, 0, tzinfo=MSK)

    slot = services.create_schedule(
        db,
        ScheduleCreate(
            room_id=room.id,
            presentation_id=presentation.id,
            start_time=start,
            end_time=start + timedelta(hours=1),
        ),
    )

    conflict = services.find_overlapping_schedule(
        db,
        room_id=room.id,
        start_time=start + timedelta(minutes=15),
        end_time=start + timedelta(minutes=75),
        exclude_id=slot.id,
    )
    assert conflict is None


def test_touching_slots_do_not_overlap(db):
    """Доклад, начинающийся ровно в момент окончания предыдущего, не считается пересечением."""
    room, (first, _) = make_room_and_presentations(db)
    start = datetime(2026, 8, 1, 10, 0, tzinfo=MSK)

    services.create_schedule(
        db,
        ScheduleCreate(
            room_id=room.id,
            presentation_id=first.id,
            start_time=start,
            end_time=start + timedelta(hours=1),
        ),
    )

    conflict = services.find_overlapping_schedule(
        db,
        room_id=room.id,
        start_time=start + timedelta(hours=1),
        end_time=start + timedelta(hours=2),
    )
    assert conflict is None
