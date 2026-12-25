from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, date
from pydantic import BaseModel
import pytz
from database import get_db
from models import NotificationLog
from services import scheduler as sched
from services.fonnte import send_whatsapp_message

router = APIRouter(prefix="/api/notifications", tags=["Notifications & WhatsApp"])

jakarta_tz = pytz.timezone("Asia/Jakarta")

class TestMessage(BaseModel):
    message: Optional[str] = "🔔 Test pesan dari Web Personal Assistant."

@router.get("/logs")
def get_logs(limit: int = 30, db: Session = Depends(get_db)):
    logs = db.query(NotificationLog).order_by(NotificationLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "notification_date": l.notification_date.isoformat(),
            "message_type": l.message_type,
            "status": l.status,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]

@router.post("/test")
def test_send(payload: TestMessage):
    res = send_whatsapp_message(payload.message)
    return {"fonnte_response": res}

@router.post("/send/morning-briefing")
def trigger_morning_briefing():
    sched.job_morning_briefing()
    return {"message": "Morning briefing job executed (check logs)."}

@router.post("/send/evening-evaluation")
def trigger_evening_evaluation():
    sched.job_evening_evaluation()
    return {"message": "Evening evaluation job executed (check logs)."}

@router.post("/send/payday")
def trigger_payday():
    sched.job_payday_reminder()
    return {"message": "Payday reminder job executed (check logs)."}

@router.post("/catch-up")
def trigger_catch_up():
    sched.check_startup_catchup()
    return {"message": "Startup catch-up check executed (check logs)."}
