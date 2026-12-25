from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import date
from calendar import monthrange
from pydantic import BaseModel
from database import get_db
from models import Category, Transaction, Wishlist

router = APIRouter(prefix="/api/finance", tags=["Finance & Savings"])

DEFAULT_CATEGORIES = [
    ("Pemasukan", "income"),
    ("Pengeluaran", "expense"),
    ("Belanja Bulanan", "expense"),
    ("Skincare", "expense"),
    ("PKT", "expense"),
    ("Tabungan", "savings"),
]

# ---------- Schemas ----------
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

# ---------- Helpers ----------
def applies_to_month(tx: Transaction, year: int, month: int) -> bool:
    """Check whether a transaction contributes to the given month."""
    start = tx.transaction_date
    # months difference from start month
    diff = (year - start.year) * 12 + (month - start.month)
    if diff < 0:
        return False

    if tx.expense_type == "one_time":
        return diff == 0
    if tx.expense_type == "fixed_recurring":
        return bool(tx.is_active)
    if tx.expense_type == "installment":
        if not tx.tenor_total:
            return False
        return diff < tx.tenor_total
    return False

def tx_to_dict(tx: Transaction) -> dict:
    category_name = tx.category.name if tx.category else None
    category_type = tx.category.category_type if tx.category else None
    return {
        "id": tx.id,
        "title": tx.title,
        "amount": float(tx.amount),
        "category_id": tx.category_id,
        "category_name": category_name,
        "category_type": category_type,
        "transaction_date": tx.transaction_date.isoformat(),
        "expense_type": tx.expense_type,
        "tenor_total": tx.tenor_total,
        "tenor_current": tx.tenor_current,
        "is_active": tx.is_active,
    }

# ---------- Categories ----------
@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cats = db.query(Category).order_by(Category.category_type, Category.name).all()
    return [
        {"id": c.id, "name": c.name, "category_type": c.category_type}
        for c in cats
    ]

@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    if payload.category_type not in ("income", "expense", "savings"):
        raise HTTPException(status_code=400, detail="category_type must be income/expense/savings")
    existing = db.query(Category).filter(Category.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Category already exists")
    cat = Category(name=payload.name, category_type=payload.category_type)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return {"message": "Category created", "id": cat.id}

@router.post("/seed-categories")
def seed_categories(db: Session = Depends(get_db)):
    created = []
    for name, ctype in DEFAULT_CATEGORIES:
        if not db.query(Category).filter(Category.name == name).first():
            db.add(Category(name=name, category_type=ctype))
            created.append(name)
    db.commit()
    return {"created": created, "message": "Default categories seeded"}

# ---------- Transactions ----------
@router.get("/transactions")
def list_transactions(
    year: Optional[int] = None,
    month: Optional[int] = None,
    expense_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Transaction)
    if expense_type:
        query = query.filter(Transaction.expense_type == expense_type)

    txs = query.order_by(Transaction.transaction_date.desc()).all()
    if year and month:
        txs = [t for t in txs if applies_to_month(t, year, month)]
    return [tx_to_dict(t) for t in txs]

@router.post("/transactions", status_code=status.HTTP_201_CREATED)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    if payload.expense_type not in ("one_time", "fixed_recurring", "installment"):
        raise HTTPException(status_code=400, detail="Invalid expense_type")
    if payload.expense_type == "installment" and (not payload.tenor_total or payload.tenor_total < 1):
        raise HTTPException(status_code=400, detail="tenor_total is required for installment")
    if payload.category_id and not db.query(Category).filter(Category.id == payload.category_id).first():
        raise HTTPException(status_code=404, detail="Category not found")

    tx = Transaction(
        title=payload.title,
        amount=payload.amount,
        category_id=payload.category_id,
        transaction_date=payload.transaction_date,
        expense_type=payload.expense_type,
        tenor_total=payload.tenor_total if payload.expense_type == "installment" else None,
        tenor_current=1 if payload.expense_type == "installment" else None,
        is_active=True,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return {"message": "Transaction created", "id": tx.id}

@router.delete("/transactions/{tx_id}")
def delete_transaction(tx_id: int, db: Session = Depends(get_db)):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    db.delete(tx)
    db.commit()
    return {"message": "Transaction deleted"}

# ---------- Monthly Summary ----------
@router.get("/summary")
def monthly_summary(year: int, month: int, db: Session = Depends(get_db)):
    if not (1 <= month <= 12):
        raise HTTPException(status_code=400, detail="month must be 1-12")

    txs = db.query(Transaction).all()
    active_txs = [t for t in txs if applies_to_month(t, year, month)]

    total_income = 0.0
    total_expense = 0.0
    total_savings = 0.0
    per_category: dict = {}

    for t in active_txs:
        ctype = t.category.category_type if t.category else "expense"
        amount = float(t.amount)
        cat_name = t.category.name if t.category else "Tanpa Kategori"
        if ctype == "income":
            total_income += amount
        elif ctype == "savings":
            total_savings += amount
        else:
            total_expense += amount

        key = f"{cat_name}"
        per_category.setdefault(key, {"name": cat_name, "type": ctype, "total": 0.0})
        per_category[key]["total"] += amount

    remaining = total_income - total_expense - total_savings
    days_in_month = monthrange(year, month)[1]
    today = date.today()
    if today.year == year and today.month == month:
        remaining_days = max(days_in_month - today.day + 1, 1)
    else:
        remaining_days = days_in_month

    daily = remaining / remaining_days if remaining_days else 0
    weekly = daily * 7

    return {
        "year": year,
        "month": month,
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "total_savings": round(total_savings, 2),
        "remaining_money": round(remaining, 2),
        "days_in_month": days_in_month,
        "remaining_days": remaining_days,
        "daily_allowance": round(daily, 2),
        "weekly_allowance": round(weekly, 2),
        "per_category": sorted(per_category.values(), key=lambda x: x["total"], reverse=True),
    }

# ---------- Wishlist ----------
@router.get("/wishlist")
def list_wishlist(status_filter: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Wishlist)
    if status_filter:
        query = query.filter(Wishlist.status == status_filter)
    items = query.order_by(Wishlist.created_at.desc()).all()
    return [
        {
            "id": w.id,
            "title": w.title,
            "estimated_price": float(w.estimated_price),
            "priority": w.priority,
            "status": w.status,
        }
        for w in items
    ]

@router.post("/wishlist", status_code=status.HTTP_201_CREATED)
def create_wishlist(payload: WishlistCreate, db: Session = Depends(get_db)):
    item = Wishlist(
        title=payload.title,
        estimated_price=payload.estimated_price,
        priority=payload.priority,
        status="pending",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"message": "Wishlist item created", "id": item.id}

@router.patch("/wishlist/{item_id}/status")
def update_wishlist_status(item_id: int, payload: WishlistStatusUpdate, db: Session = Depends(get_db)):
    if payload.status not in ("pending", "purchased", "cancelled"):
        raise HTTPException(status_code=400, detail="Invalid status")
    item = db.query(Wishlist).filter(Wishlist.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Wishlist item not found")
    item.status = payload.status
    db.commit()
    return {"message": f"Wishlist status updated to {payload.status}"}

@router.delete("/wishlist/{item_id}")
def delete_wishlist(item_id: int, db: Session = Depends(get_db)):
    item = db.query(Wishlist).filter(Wishlist.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Wishlist item not found")
    db.delete(item)
    db.commit()
    return {"message": "Wishlist item deleted"}
