import os
from datetime import datetime
from fastapi import APIRouter
from sqlalchemy import text
from database import engine
from services.scheduler import scheduler, PAYDAY_DAY, PAYDAY_HOUR

router = APIRouter(prefix="/api/system", tags=["System"])


@router.get("/health")
def health():
    db_ok, db_error = True, None
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as e:
        db_ok, db_error = False, str(e).split("\n")[0]

    jobs = []
    if scheduler.running:
        for job in scheduler.get_jobs():
            jobs.append({"id": job.id, "next_run": str(job.next_run_time)})

    return {
        "status": "ok" if db_ok else "degraded",
        "database_connected": db_ok,
        "database_error": db_error,
        "scheduler_running": scheduler.running,
        "jobs": jobs,
        "timezone": os.getenv("TZ", "Asia/Jakarta"),
        "now": datetime.now().isoformat(),
        "payday": {"day": PAYDAY_DAY, "hour": PAYDAY_HOUR},
    }


@router.get("/config")
def config():
    """Public-safe configuration (no secrets)."""
    return {
        "timezone": "Asia/Jakarta",
        "payday_day": PAYDAY_DAY,
        "payday_hour": PAYDAY_HOUR,
        "whatsapp_configured": bool(os.getenv("FONNTE_API_TOKEN")) and bool(os.getenv("FONNTE_TARGET_PHONE")),
    }
