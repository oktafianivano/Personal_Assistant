"""CRUD keuangan: kategori, transaksi, ringkasan bulanan, wishlist."""

from calendar import monthrange
from datetime import date
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models import Category, Transaction, Wishlist
from app.schemas import TransactionCreate, WishlistCreate
from app.utils import DEFAULT_CATEGORIES, applies_to_month


# ---------- Categories ----------
def list_categories(db: Session) -> List[Category]:
    return db.query(Category).order_by(Category.category_type, Category.name).all()


def get_category(db: Session, category_id: int) -> Optional[Category]:
    return db.query(Category).filter(Category.id == category_id).first()


def get_category_by_name(db: Session, name: str) -> Optional[Category]:
    return db.query(Category).filter(Category.name == name).first()


def get_category_by_name_ci(db: Session, name: str) -> Optional[Category]:
    return db.query(Category).filter(Category.name.ilike(name)).first()


def create_category(db: Session, name: str, category_type: str) -> Category:
    cat = Category(name=name, category_type=category_type)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


def seed_default_categories(db: Session) -> List[str]:
    """Buat kategori bawaan yang belum ada. Return daftar nama yang baru dibuat."""
    created: List[str] = []
    for name, ctype in DEFAULT_CATEGORIES:
        if not db.query(Category).filter(Category.name == name).first():
            db.add(Category(name=name, category_type=ctype))
            created.append(name)
    db.commit()
    return created


# ---------- Transactions ----------
def list_transactions(
    db: Session,
    year: Optional[int] = None,
    month: Optional[int] = None,
    expense_type: Optional[str] = None,
) -> List[Transaction]:
    query = db.query(Transaction)
    if expense_type:
        query = query.filter(Transaction.expense_type == expense_type)
    txs = query.order_by(Transaction.transaction_date.desc()).all()
    if year and month:
        txs = [t for t in txs if applies_to_month(t, year, month)]
    return txs


def get_transaction(db: Session, tx_id: int) -> Optional[Transaction]:
    return db.query(Transaction).filter(Transaction.id == tx_id).first()


def create_transaction(db: Session, payload: TransactionCreate) -> Transaction:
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
    return tx


def delete_transaction(db: Session, tx: Transaction) -> None:
    db.delete(tx)
    db.commit()


# ---------- Monthly Summary ----------
def monthly_summary(db: Session, year: int, month: int) -> dict:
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
def list_wishlist(db: Session, status: Optional[str] = None) -> List[Wishlist]:
    query = db.query(Wishlist)
    if status:
        query = query.filter(Wishlist.status == status)
    return query.order_by(Wishlist.created_at.desc()).all()


def get_wishlist_item(db: Session, item_id: int) -> Optional[Wishlist]:
    return db.query(Wishlist).filter(Wishlist.id == item_id).first()


def create_wishlist_item(db: Session, payload: WishlistCreate) -> Wishlist:
    item = Wishlist(
        title=payload.title,
        estimated_price=payload.estimated_price,
        priority=payload.priority,
        status="pending",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_wishlist_status(db: Session, item: Wishlist, status: str) -> Wishlist:
    item.status = status
    db.commit()
    return item


def delete_wishlist_item(db: Session, item: Wishlist) -> None:
    db.delete(item)
    db.commit()
