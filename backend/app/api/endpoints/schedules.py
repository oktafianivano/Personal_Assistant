"""Endpoint jadwal & tugas."""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import schedule as crud_schedule
from app.database import get_db
from app.schemas import ScheduleCreate, ScheduleReschedule, ScheduleUpdateStatus
from app.utils import schedule_to_dict

router = APIRouter(prefix="/schedules")


@router.get("/", response_model=List[dict])
def get_schedules(target_date: Optional[date] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    items = crud_schedule.list_schedules(db, target_date=target_date, status=status)
    return [schedule_to_dict(item) for item in items]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_schedule(payload: ScheduleCreate, db: Session = Depends(get_db)):
    new_item = crud_schedule.create_schedule(db, payload)
    return {"message": "Schedule/Task created successfully", "id": new_item.id}


@router.patch("/{item_id}/status")
def update_status(item_id: int, payload: ScheduleUpdateStatus, db: Session = Depends(get_db)):
    item = crud_schedule.get_schedule(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if payload.status not in ["pending", "done", "skipped", "rescheduled"]:
        raise HTTPException(status_code=400, detail="Invalid status value")

    crud_schedule.update_schedule_status(db, item, payload.status)
    return {"message": f"Status updated to {payload.status}", "id": item.id}


@router.post("/{item_id}/reschedule")
def reschedule_item(item_id: int, payload: ScheduleReschedule, db: Session = Depends(get_db)):
    item = crud_schedule.get_schedule(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    crud_schedule.reschedule(db, item, payload)
    return {"message": "Rescheduled successfully", "id": item.id, "reschedule_count": item.reschedule_count}
