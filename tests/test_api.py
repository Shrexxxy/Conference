"""Тесты через HTTP: проверяют роутеры, роли и коды ответов."""

from datetime import datetime, timedelta, timezone

from app.models import Presentation, Room, User, UserRole

MSK = timezone(timedelta(hours=3))
START = datetime(2026, 8, 1, 10, 0, tzinfo=MSK)


def make_user(db, email: str, role: UserRole) -> User:
    user = User(full_name=f"Тест {email}", email=email, role=role.value)
    db.add(user)
    db.flush()
    return user


def slot_body(room_id: int, presentation_id: int, start: datetime, hours: int = 1) -> dict:
    return {
        "room_id": room_id,
        "presentation_id": presentation_id,
        "start_time": start.isoformat(),
        "end_time": (start + timedelta(hours=hours)).isoformat(),
    }


def test_busy_room_returns_409(client, db):
    """409, когда доклад в занятое время той же аудитории"""
    presenter = make_user(db, "presenter1@test.example.com", UserRole.presenter)
    room = Room(name="Тестовая аудитория 1", capacity=10)
    first = Presentation(title="Первый доклад", presenters=[presenter])
    second = Presentation(title="Второй доклад", presenters=[presenter])
    db.add_all([room, first, second])
    db.flush()

    headers = {"X-User-Id": str(presenter.id)}

    created = client.post("/schedule", json=slot_body(room.id, first.id, START), headers=headers)
    assert created.status_code == 201

    # второй доклад начинается за полчаса до конца первого
    conflicting = client.post(
        "/schedule",
        json=slot_body(room.id, second.id, START + timedelta(minutes=30)),
        headers=headers,
    )
    assert conflicting.status_code == 409
    assert "занята" in conflicting.json()["detail"]


def test_enrollment_allowed_only_for_listener(client, db):
    """Записаться на доклад может слушатель, но не докладчик"""
    presenter = make_user(db, "presenter2@test.example.com", UserRole.presenter)
    listener = make_user(db, "listener2@test.example.com", UserRole.listener)
    presentation = Presentation(title="Доклад для слушателей", presenters=[presenter])
    db.add(presentation)
    db.flush()

    body = {"presentation_id": presentation.id}

    by_presenter = client.post("/enrollments", json=body, headers={"X-User-Id": str(presenter.id)})
    assert by_presenter.status_code == 403

    by_listener = client.post("/enrollments", json=body, headers={"X-User-Id": str(listener.id)})
    assert by_listener.status_code == 201
    assert by_listener.json() == {"user_id": listener.id, "presentation_id": presentation.id}


def test_presenter_sees_only_own_presentations(client, db):
    """В списке докладов видны только свои доклады, чужой нельзя даже изменить"""
    ivan = make_user(db, "ivan3@test.example.com", UserRole.presenter)
    maria = make_user(db, "maria3@test.example.com", UserRole.presenter)
    presentation = Presentation(title="Доклад Ивана", presenters=[ivan])
    db.add(presentation)
    db.flush()

    ivan_titles = [p["title"] for p in client.get("/presentations", headers={"X-User-Id": str(ivan.id)}).json()]
    assert ivan_titles == ["Доклад Ивана"]

    assert client.get("/presentations", headers={"X-User-Id": str(maria.id)}).json() == []

    stolen = client.put(
        f"/presentations/{presentation.id}",
        json={"title": "Теперь мой", "presenter_ids": []},
        headers={"X-User-Id": str(maria.id)},
    )
    assert stolen.status_code == 403
