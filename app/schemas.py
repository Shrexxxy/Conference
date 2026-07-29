from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models import UserRole


class RoomCreate(BaseModel):
    name: str
    capacity: int


class RoomRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int


class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    role: UserRole


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: UserRole


class PresentationCreate(BaseModel):
    title: str
    description: str | None = None
    presenter_ids: list[int] = []


class PresentationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    presenters: list[UserRead]


class ScheduleSlotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start_time: datetime
    end_time: datetime
    presentation: PresentationRead


class RoomScheduleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int
    schedules: list[ScheduleSlotRead]


class ScheduleCreate(BaseModel):
    room_id: int
    presentation_id: int
    start_time: datetime
    end_time: datetime


class ScheduleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    presentation_id: int
    start_time: datetime
    end_time: datetime
