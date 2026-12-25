"""Endpoint keuangan: kategori, transaksi, ringkasan bulanan, wishlist."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import finance as crud_finance
from app.database import get_db
from app.schemas import CategoryCreate, TransactionCreate, WishlistCreate, WishlistStatusUpdate
from app.utils import tx_to_dict, wishlist_to_dict

router = APIRouter(prefix="/finance")


# ---------- Categories ----------
@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cats = crud_finance.list_categories(db)
    return [{"id": c.id, "name": c.name, "category_type": c.category_type} for c in cats]


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    if payload.category_type not in ("income", "expense", "savings"):
        raise HTTPException(status_code=400, detail="category_type must be income/expense/savings")
    if crud_finance.get_category_by_name(db, payload.name):
        raise HTTPException(status_code=400, detail="Category already exists")
    cat = crud_finance.create_category(db, payload.name, payload.category_type)
    return {"message": "Category created", "id": cat.id}


@router.post("/seed-categories")
def seed_categories(db: Session = Depends(get_db)):
    created = crud_finance.seed_default_categories(db)
    return {"created": created, "message": "Default categories seeded"}


# ---------- Transactions ----------
@router.get("/transactions")
def list_transactions(
    year: Optional[int] = None,
    month: Optional[int] = None,
    expense_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    txs = crud_finance.list_transactions(db, year=year, month=month, expense_type=expense_type)
    return [tx_to_dict(t) for t in txs]


@router.post("/transactions", status_code=status.HTTP_201_CREATED)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    if payload.expense_type not in ("one_time", "fixed_recurring", "installment"):
        raise HTTPException(status_code=400, detail="Invalid expense_type")
    if payload.expense_type == "installment" and (not payload.tenor_total or payload.tenor_total < 1):
        raise HTTPException(status_code=400, detail="tenor_total is required for installment")
    if payload.category_id and not crud_finance.get_category(db, payload.category_id):
        raise HTTPException(status_code=404, detail="Category not found")

    tx = crud_finance.create_transaction(db, payload)
    return {"message": "Transaction created", "id": tx.id}


@router.delete("/transactions/{tx_id}")
def delete_transaction(tx_id: int, db: Session = Depends(get_db)):
    tx = crud_finance.get_transaction(db, tx_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    crud_finance.delete_transaction(db, tx)
    return {"message": "Transaction deleted"}


# ---------- Monthly Summary ----------
@router.get("/summary")
def monthly_summary(year: int, month: int, db: Session = Depends(get_db)):
    if not (1 <= month <= 12):
        raise HTTPException(status_code=400, detail="month must be 1-12")
    return crud_finance.monthly_summary(db, year, month)


# ---------- Wishlist ----------
@router.get("/wishlist")
def list_wishlist(status_filter: Optional[str] = None, db: Session = Depends(get_db)):
    items = crud_finance.list_wishlist(db, status=status_filter)
    return [wishlist_to_dict(w) for w in items]


@router.post("/wishlist", status_code=status.HTTP_201_CREATED)
def create_wishlist(payload: WishlistCreate, db: Session = Depends(get_db)):
    item = crud_finance.create_wishlist_item(db, payload)
    return {"message": "Wishlist item created", "id": item.id}


@router.patch("/wishlist/{item_id}/status")
def update_wishlist_status(item_id: int, payload: WishlistStatusUpdate, db: Session = Depends(get_db)):
    if payload.status not in ("pending", "purchased", "cancelled"):
        raise HTTPException(status_code=400, detail="Invalid status")
    item = crud_finance.get_wishlist_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Wishlist item not found")
    crud_finance.update_wishlist_status(db, item, payload.status)
    return {"message": f"Wishlist status updated to {payload.status}"}


@router.delete("/wishlist/{item_id}")
def delete_wishlist(item_id: int, db: Session = Depends(get_db)):
    item = crud_finance.get_wishlist_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Wishlist item not found")
    crud_finance.delete_wishlist_item(db, item)
    return {"message": "Wishlist item deleted"}
