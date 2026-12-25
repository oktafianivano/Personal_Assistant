"""CRUD log notifikasi WhatsApp."""

from typing import List

from sqlalchemy.orm import Session

from app.models import NotificationLog


def list_notification_logs(db: Session, limit: int = 30) -> List[NotificationLog]:
    return db.query(NotificationLog).order_by(NotificationLog.created_at.desc()).limit(limit).all()


def serialize_log(log: NotificationLog) -> dict:
    return {
        "id": log.id,
        "notification_date": log.notification_date.isoformat(),
        "message_type": log.message_type,
        "status": log.status,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }
