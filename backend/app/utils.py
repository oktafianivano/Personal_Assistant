"""Helper / fungsi bantu lintas modul."""

from typing import Optional

from app.models import ScheduleTask, Transaction

DEFAULT_CATEGORIES = [
    ("Pemasukan", "income"),
    ("Pengeluaran", "expense"),
    ("Belanja Bulanan", "expense"),
    ("Skincare", "expense"),
    ("PKT", "expense"),
    ("Tabungan", "savings"),
]


def applies_to_month(tx: Transaction, year: int, month: int) -> bool:
    """Cek apakah transaksi ikut dihitung pada bulan & tahun tertentu."""
    start = tx.transaction_date
    # selisih bulan dari bulan mulai transaksi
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


def schedule_to_dict(item: ScheduleTask) -> dict:
    return {
        "id": item.id,
        "title": item.title,
        "description": item.description,
        "item_type": item.item_type,
        "scheduled_date": item.scheduled_date.isoformat(),
        "scheduled_time": item.scheduled_time.strftime("%H:%M") if item.scheduled_time else None,
        "status": item.status,
        "reschedule_count": item.reschedule_count,
        "original_date": item.original_date.isoformat() if item.original_date else None,
    }


def wishlist_to_dict(item) -> dict:
    return {
        "id": item.id,
        "title": item.title,
        "estimated_price": float(item.estimated_price),
        "priority": item.priority,
        "status": item.status,
    }


def optional_int(value: Optional[int]) -> Optional[int]:
    return int(value) if value is not None else None
