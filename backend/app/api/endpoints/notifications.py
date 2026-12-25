"""Endpoint notifikasi WhatsApp: log, uji kirim, trigger job scheduler."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import scheduler as sched
from app.crud import notification as crud_notification
from app.database import get_db
from app.schemas import TestMessage
from app.services.fonnte import send_whatsapp_message

router = APIRouter(prefix="/notifications")


@router.get("/logs")
def get_logs(limit: int = 30, db: Session = Depends(get_db)):
    logs = crud_notification.list_notification_logs(db, limit=limit)
    return [crud_notification.serialize_log(log) for log in logs]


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
