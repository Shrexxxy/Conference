import enum
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(str, enum.Enum):
    """Роли пользователей"""

    presenter = "presenter"
    listener = "listener"

presentation_presenters = Table(
    "presentation_presenters",
    Base.metadata,
    Column("presentation_id", ForeignKey("presentations.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)

# Записи слушателей на доклады.
registrations = Table(
    "registrations",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("presentation_id", ForeignKey("presentations.id", ondelete="CASCADE"), primary_key=True),
)


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    capacity: Mapped[int] = mapped_column()

    schedules: Mapped[list["Schedule"]] = relationship(
        back_populates="room", order_by="Schedule.start_time"
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    role: Mapped[str] = mapped_column(String(20), default=UserRole.listener.value)

    presentations: Mapped[list["Presentation"]] = relationship(
        secondary=presentation_presenters, back_populates="presenters"
    )
    registered_presentations: Mapped[list["Presentation"]] = relationship(
        secondary=registrations, back_populates="listeners"
    )


class Presentation(Base):
    __tablename__ = "presentations"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)

    presenters: Mapped[list["User"]] = relationship(
        secondary=presentation_presenters, back_populates="presentations"
    )
    listeners: Mapped[list["User"]] = relationship(
        secondary=registrations, back_populates="registered_presentations"
    )
    schedule: Mapped["Schedule | None"] = relationship(back_populates="presentation")


class Schedule(Base):
    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"), index=True)
    presentation_id: Mapped[int] = mapped_column(
        ForeignKey("presentations.id", ondelete="CASCADE"), unique=True
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    room: Mapped["Room"] = relationship(back_populates="schedules")
    presentation: Mapped["Presentation"] = relationship(back_populates="schedule")
