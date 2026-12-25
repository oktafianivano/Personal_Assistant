"""Endpoint vault akun (password terenkripsi)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import vault as crud_vault
from app.database import get_db
from app.schemas import VaultCreate, VaultUpdate

router = APIRouter(prefix="/vault")


@router.get("/")
def get_vault_accounts(search: Optional[str] = None, db: Session = Depends(get_db)):
    accounts = crud_vault.list_vault_accounts(db, search=search)
    return [crud_vault.serialize_account(a) for a in accounts]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_vault_account(payload: VaultCreate, db: Session = Depends(get_db)):
    acc = crud_vault.create_vault_account(db, payload)
    return {"message": "Account stored securely in vault", "id": acc.id}


@router.patch("/{account_id}")
def update_vault_account(account_id: int, payload: VaultUpdate, db: Session = Depends(get_db)):
    acc = crud_vault.get_vault_account(db, account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")

    ok = crud_vault.update_vault_account(db, acc, payload)
    if not ok:
        raise HTTPException(status_code=400, detail="Minimal satu identifier diperlukan")
    return {"message": "Account updated"}


@router.delete("/all")
def delete_all_vault(confirm: str, db: Session = Depends(get_db)):
    if confirm != "HAPUS":
        raise HTTPException(status_code=400, detail="Tambahkan ?confirm=HAPUS untuk menghapus semua akun")
    count = crud_vault.delete_all_vault_accounts(db)
    return {"deleted": count}


@router.delete("/{account_id}")
def delete_vault_account(account_id: int, db: Session = Depends(get_db)):
    acc = crud_vault.get_vault_account(db, account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")
    crud_vault.delete_vault_account(db, acc)
    return {"message": "Account deleted successfully"}
