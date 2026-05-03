from fastapi import APIRouter
from pydantic import BaseModel
from .database import SessionLocal
from .models import UserPreference

router = APIRouter(prefix="/user", tags=["user"])


class TimezoneUpdate(BaseModel):
    user_id: int
    timezone: str


@router.post("/timezone")
def set_timezone(payload: TimezoneUpdate):
    db = SessionLocal()
    try:
        pref = db.query(UserPreference).filter(UserPreference.user_id == payload.user_id).first()
        if pref:
            pref.timezone = payload.timezone
        else:
            pref = UserPreference(user_id=payload.user_id, timezone=payload.timezone)
            db.add(pref)
        db.commit()
    finally:
        db.close()
    return {"status": "ok", "timezone": payload.timezone}


@router.get("/timezone/{user_id}")
def get_timezone(user_id: int):
    db = SessionLocal()
    try:
        pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    finally:
        db.close()
    return {"timezone": pref.timezone if pref else "UTC"}
