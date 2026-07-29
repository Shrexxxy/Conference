from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import RoomScheduleRead

router = APIRouter(prefix="/schedule", tags=["schedule"])


@router.get("", response_model=list[RoomScheduleRead])
def get_schedule(db: Session = Depends(get_db)):
    return services.get_schedule_by_rooms(db)
