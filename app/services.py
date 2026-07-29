from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Presentation, Room, Schedule, User
from app.schemas import PresentationCreate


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
