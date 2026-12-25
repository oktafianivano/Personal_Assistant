"""Skema Pydantic untuk validasi request API."""

from datetime import date, time
from typing import List, Optional

from pydantic import BaseModel, field_validator


# ---------- Auth ----------
class AuthPayload(BaseModel):
    username: str
    password: str


# ---------- Schedules ----------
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


# ---------- Finance ----------
class CategoryCreate(BaseModel):
    name: str
    category_type: str  # 'income' | 'expense' | 'savings'


class TransactionCreate(BaseModel):
    title: str
    amount: float
    category_id: Optional[int] = None
    transaction_date: date
    expense_type: str = "one_time"  # 'one_time' | 'fixed_recurring' | 'installment'
    tenor_total: Optional[int] = None  # required when installment


class WishlistCreate(BaseModel):
    title: str
    estimated_price: float
    priority: str = "Prioritas Menengah"


class WishlistStatusUpdate(BaseModel):
    status: str  # 'pending' | 'purchased' | 'cancelled'


# ---------- Vault ----------
class VaultBase(BaseModel):
    account_category: str
    account_name: str
    identifiers: List[str] = []  # bisa >1: no HP dan email, satu password
    notes: Optional[str] = None


class VaultCreate(VaultBase):
    password: str  # plain, akan dienkripsi

    @field_validator("identifiers")
    @classmethod
    def clean_identifiers(cls, values: List[str]) -> List[str]:
        cleaned = []
        for v in values:
            v = (v or "").strip()
            if v and v not in cleaned:
                cleaned.append(v)
        if not cleaned:
            raise ValueError("Minimal satu identifier (email/username/no HP)")
        return cleaned


class VaultUpdate(BaseModel):
    account_category: Optional[str] = None
    account_name: Optional[str] = None
    identifiers: Optional[List[str]] = None
    password: Optional[str] = None  # kosong = jangan ubah
    notes: Optional[str] = None


# ---------- Notifications ----------
class TestMessage(BaseModel):
    message: Optional[str] = "🔔 Test pesan dari Web Personal Assistant."
