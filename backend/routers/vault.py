from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from pydantic import BaseModel, field_validator
from database import get_db
from models import VaultAccount, VaultIdentifier
from services.crypto import encrypt_password, decrypt_password

router = APIRouter(prefix="/api/vault", tags=["Account Vault"])


class VaultBase(BaseModel):
    account_category: str
    account_name: str
    identifiers: List[str] = []   # bisa >1: no HP dan email, satu password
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


def _sync_identifiers(account: VaultAccount, values: List[str]):
    cleaned = []
    for v in values:
        v = (v or "").strip()
        if v and v not in cleaned:
            cleaned.append(v)
    if not cleaned:
        raise HTTPException(status_code=400, detail="Minimal satu identifier diperlukan")

    account.identifier = cleaned[0]
    account.identifiers.clear()
    for extra in cleaned[1:]:
        account.identifiers.append(VaultIdentifier(value=extra))


def _serialize(acc: VaultAccount) -> dict:
    all_ids = [acc.identifier] + [i.value for i in acc.identifiers if i.value != acc.identifier]
    return {
        "id": acc.id,
        "account_category": acc.account_category,
        "account_name": acc.account_name,
        "identifier": acc.identifier,
        "identifiers": all_ids,
        "password": decrypt_password(acc.encrypted_password),
        "notes": acc.notes,
    }


@router.get("/")
def get_vault_accounts(search: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(VaultAccount)
    if search:
        pattern = f"%{search}%"
        query = (
            query.outerjoin(VaultIdentifier, VaultIdentifier.account_id == VaultAccount.id)
            .filter(
                or_(
                    VaultAccount.account_name.ilike(pattern),
                    VaultAccount.identifier.ilike(pattern),
                    VaultAccount.account_category.ilike(pattern),
                    VaultIdentifier.value.ilike(pattern),
                )
            )
            .distinct()
        )
    return [_serialize(a) for a in query.order_by(VaultAccount.account_category, VaultAccount.account_name).all()]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_vault_account(payload: VaultCreate, db: Session = Depends(get_db)):
    acc = VaultAccount(
        account_category=payload.account_category,
        account_name=payload.account_name,
        identifier=payload.identifiers[0],
        encrypted_password=encrypt_password(payload.password) if payload.password else "",
        notes=payload.notes,
    )
    _sync_identifiers(acc, payload.identifiers)
    db.add(acc)
    db.commit()
    db.refresh(acc)
    return {"message": "Account stored securely in vault", "id": acc.id}


@router.patch("/{account_id}")
def update_vault_account(account_id: int, payload: VaultUpdate, db: Session = Depends(get_db)):
    acc = db.query(VaultAccount).filter(VaultAccount.id == account_id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")

    if payload.account_category is not None:
        acc.account_category = payload.account_category
    if payload.account_name is not None:
        acc.account_name = payload.account_name
    if payload.password:
        acc.encrypted_password = encrypt_password(payload.password)
    if payload.notes is not None:
        acc.notes = payload.notes or None
    if payload.identifiers is not None:
        _sync_identifiers(acc, payload.identifiers)

    db.commit()
    return {"message": "Account updated"}


@router.delete("/all")
def delete_all_vault(confirm: str, db: Session = Depends(get_db)):
    if confirm != "HAPUS":
        raise HTTPException(status_code=400, detail="Tambahkan ?confirm=HAPUS untuk menghapus semua akun")
    count = db.query(VaultAccount).delete()
    db.commit()
    return {"deleted": count}


@router.delete("/{account_id}")
def delete_vault_account(account_id: int, db: Session = Depends(get_db)):
    acc = db.query(VaultAccount).filter(VaultAccount.id == account_id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")
    db.delete(acc)
    db.commit()
    return {"message": "Account deleted successfully"}
