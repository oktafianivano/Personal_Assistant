"""CRUD jadwal & tugas."""

from datetime import date
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models import ScheduleTask
from app.schemas import ScheduleCreate, ScheduleReschedule


def list_schedules(
    db: Session, target_date: Optional[date] = None, status: Optional[str] = None
) -> List[ScheduleTask]:
    query = db.query(ScheduleTask)
    if target_date:
        query = query.filter(ScheduleTask.scheduled_date == target_date)
    if status:
        query = query.filter(ScheduleTask.status == status)
    return query.order_by(ScheduleTask.scheduled_date.asc(), ScheduleTask.scheduled_time.asc()).all()


def get_schedule(db: Session, item_id: int) -> Optional[ScheduleTask]:
    return db.query(ScheduleTask).filter(ScheduleTask.id == item_id).first()


def create_schedule(db: Session, payload: ScheduleCreate) -> ScheduleTask:
    item = ScheduleTask(
        title=payload.title,
        description=payload.description,
        item_type=payload.item_type,
        scheduled_date=payload.scheduled_date,
        scheduled_time=payload.scheduled_time,
        status="pending",
        reschedule_count=0,
        original_date=payload.scheduled_date,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_schedule_status(db: Session, item: ScheduleTask, status: str) -> ScheduleTask:
    item.status = status
    db.commit()
    return item


def reschedule(db: Session, item: ScheduleTask, payload: ScheduleReschedule) -> ScheduleTask:
    if not item.original_date:
        item.original_date = item.scheduled_date
    item.scheduled_date = payload.new_date
    item.scheduled_time = payload.new_time
    item.status = "rescheduled"
    item.reschedule_count = (item.reschedule_count or 0) + 1
    db.commit()
    return item
