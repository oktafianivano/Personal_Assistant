"""Endpoint sistem: health check & konfigurasi publik (tanpa rahasia)."""

from datetime import datetime

from fastapi import APIRouter
from sqlalchemy import text

from app import scheduler as sched
from app.config import settings
from app.database import engine

router = APIRouter(prefix="/system")


@router.get("/health")
def health():
    db_ok, db_error = True, None
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as e:
        db_ok, db_error = False, str(e).split("\n")[0]

    jobs = []
    if sched.scheduler.running:
        for job in sched.scheduler.get_jobs():
            jobs.append({"id": job.id, "next_run": str(job.next_run_time)})

    return {
        "status": "ok" if db_ok else "degraded",
        "database_connected": db_ok,
        "database_error": db_error,
        "scheduler_running": sched.scheduler.running,
        "jobs": jobs,
        "timezone": settings.TIMEZONE,
        "now": datetime.now().isoformat(),
        "payday": {"day": sched.PAYDAY_DAY, "hour": sched.PAYDAY_HOUR},
    }


@router.get("/config")
def config():
    """Konfigurasi publik yang aman dibaca frontend (tanpa secret)."""
    return {
        "timezone": settings.TIMEZONE,
        "payday_day": sched.PAYDAY_DAY,
        "payday_hour": sched.PAYDAY_HOUR,
        "whatsapp_configured": settings.whatsapp_configured,
    }
