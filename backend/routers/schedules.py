from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, time
from pydantic import BaseModel
from database import get_db
from models import ScheduleTask

router = APIRouter(prefix="/api/schedules", tags=["Schedules & Tasks"])

class ScheduleCreate(BaseModel):
    title: str
    description: Optional[str] = None
    item_type: str = "task"  # 'event' or 'task'
    scheduled_date: date
    scheduled_time: Optional[time] = None

class ScheduleUpdateStatus(BaseModel):
    status: str  # 'done', 'skipped', 'pending'

class ScheduleReschedule(BaseModel):
    new_date: date
    new_time: Optional[time] = None

@router.get("/", response_model=List[dict])
def get_schedules(target_date: Optional[date] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(ScheduleTask)
    if target_date:
        query = query.filter(ScheduleTask.scheduled_date == target_date)
    if status:
        query = query.filter(ScheduleTask.status == status)
    
    items = query.order_by(ScheduleTask.scheduled_date.asc(), ScheduleTask.scheduled_time.asc()).all()
    
    result = []
    for item in items:
        result.append({
            "id": item.id,
            "title": item.title,
            "description": item.description,
            "item_type": item.item_type,
            "scheduled_date": item.scheduled_date.isoformat(),
            "scheduled_time": item.scheduled_time.strftime("%H:%M") if item.scheduled_time else None,
            "status": item.status,
            "reschedule_count": item.reschedule_count,
            "original_date": item.original_date.isoformat() if item.original_date else None,
        })
    return result

@router.post("/", status_code=status.HTTP_201_CREATED)
def create_schedule(payload: ScheduleCreate, db: Session = Depends(get_db)):
    new_item = ScheduleTask(
        title=payload.title,
        description=payload.description,
        item_type=payload.item_type,
        scheduled_date=payload.scheduled_date,
        scheduled_time=payload.scheduled_time,
        status="pending",
        reschedule_count=0,
        original_date=payload.scheduled_date
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return {"message": "Schedule/Task created successfully", "id": new_item.id}

@router.patch("/{item_id}/status")
def update_status(item_id: int, payload: ScheduleUpdateStatus, db: Session = Depends(get_db)):
    item = db.query(ScheduleTask).filter(ScheduleTask.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    if payload.status not in ['pending', 'done', 'skipped', 'rescheduled']:
        raise HTTPException(status_code=400, detail="Invalid status value")
        
    item.status = payload.status
    db.commit()
    return {"message": f"Status updated to {payload.status}", "id": item.id}

@router.post("/{item_id}/reschedule")
def reschedule_item(item_id: int, payload: ScheduleReschedule, db: Session = Depends(get_db)):
    item = db.query(ScheduleTask).filter(ScheduleTask.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
        
    if not item.original_date:
        item.original_date = item.scheduled_date
        
    item.scheduled_date = payload.new_date
    item.scheduled_time = payload.new_time
    item.status = "rescheduled"
    item.reschedule_count = (item.reschedule_count or 0) + 1
    
    db.commit()
    return {"message": "Rescheduled successfully", "id": item.id, "reschedule_count": item.reschedule_count}
