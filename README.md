# Conference API

REST API конференции: доклады, расписание по аудиториям, регистрация пользователей и запись
слушателей на доклады.

Стек: FastAPI, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic, pytest, Poetry, Docker.

## Техническое задание

[docs/task.pdf](docs/task.pdf)

## Запуск в Docker

Нужен только Docker. Поднимает Postgres и приложение, миграции применяются автоматически,
пустая база наполняется тестовыми данными.

```bash
cp .env.example .env
```

```bash
docker compose up -d --build
```

- Приложение: http://localhost:8000
- Swagger: http://localhost:8000/docs

Логи приложения:

```bash
docker compose logs -f app
```

Остановить, сохранив данные:

```bash
docker compose down
```

Остановить и удалить базу целиком:

```bash
docker compose down -v
```

## Локальный запуск

Нужны Python 3.12 и Poetry. Postgres поднимается в Docker, приложение локально.

```bash
cp .env.example .env
```

```bash
docker compose up -d db
```

```bash
poetry install
```

```bash
poetry run alembic upgrade head
```

```bash
poetry run uvicorn app.main:app --reload
```

## Миграции

Применить все миграции:

```bash
poetry run alembic upgrade head
```

Строка подключения берётся из `.env` через `app/config.py`, в `alembic.ini` она намеренно
не указана.

## Роли

- **presenter** — Докладчик. Создаёт, редактирует и удаляет свои доклады, ставит их в расписание
- **listener** — Слушатель. записывается на доклады

## Эндпоинты

Авторизация: пользователь передаёт свой id в заголовке `X-User-Id`.

| Метод | Путь | Кто может | Описание |
|---|---|---|---|
| POST | `/registrations` | все | Регистрация пользователя, в ответе `id` для `X-User-Id` |
| GET | `/schedule` | все | Расписание, разбитое по аудиториям |
| POST | `/schedule` | presenter | Поставить свой доклад в аудиторию на время |
| PUT | `/schedule/{id}` | presenter | Перенести слот |
| GET | `/rooms` | все | Список аудиторий |
| GET | `/presentations` | presenter | Свои доклады |
| GET | `/presentations/{id}` | presenter | Свой доклад |
| POST | `/presentations` | presenter | Создать доклад |
| PUT | `/presentations/{id}` | presenter | Изменить свой доклад |
| DELETE | `/presentations/{id}` | presenter | Удалить свой доклад |
| POST | `/enrollments` | listener | Записаться на доклад |
| GET | `/enrollments?presentation_id=` | все | Кто записан на доклад |

`GET /schedule` Имеет два необязательных фильтра:

| Параметр | Пример | Что делает |
|---|---|---|
| `room_id` | `?room_id=1` | расписание одной аудитории, `404` если её нет |
| `day` | `?day=2026-09-01` | только доклады за этот день, границы считаются по UTC |

Фильтры можно комбинировать: `?room_id=1&day=2026-09-01`. Аудитории без докладов
остаются в ответе с пустым списком.

Пример: докладчик создаёт доклад, в ответе приходит его `id`.

```bash
curl -X POST http://localhost:8000/presentations -H "X-User-Id: 1" -H "Content-Type: application/json" -d '{"title": "My talk", "presenter_ids": []}'
```

Ставит его в расписание (`presentation_id` из предыдущего ответа):

```bash
curl -X POST http://localhost:8000/schedule -H "X-User-Id: 1" -H "Content-Type: application/json" -d '{"room_id": 1, "presentation_id": 4, "start_time": "2026-09-01T14:00:00+03:00", "end_time": "2026-09-01T15:00:00+03:00"}'
```

Слушатель записывается на доклад:

```bash
curl -X POST http://localhost:8000/enrollments -H "X-User-Id: 3" -H "Content-Type: application/json" -d '{"presentation_id": 1}'
```

## Тесты

Нужна запущенная база: `docker compose up -d db`.

```bash
poetry run pytest -v
```

Каждый тест работает в транзакции, которая откатывается, поэтому данные в базе не остаются.

| Файл | Что проверяет |
|---|---|
| `tests/test_schedule_overlap.py` | логику пересечения времени на уровне сервисов |
| `tests/test_api.py` | коды ответов, роли и доступ к чужим докладам через HTTP |
