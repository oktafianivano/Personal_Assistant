"""CRUD vault akun (password terenkripsi AES-256-GCM)."""

from typing import List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import VaultAccount, VaultIdentifier
from app.schemas import VaultCreate, VaultUpdate
from app.services.crypto import decrypt_password, encrypt_password


def serialize_account(acc: VaultAccount) -> dict:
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


def sync_identifiers(account: VaultAccount, values: List[str]) -> bool:
    """Ganti daftar identifier akun: yang pertama jadi identifier utama, sisanya tabel tambahan.
    Return False bila tidak ada identifier valid."""
    cleaned: List[str] = []
    for v in values:
        v = (v or "").strip()
        if v and v not in cleaned:
            cleaned.append(v)
    if not cleaned:
        return False

    account.identifier = cleaned[0]
    account.identifiers.clear()
    for extra in cleaned[1:]:
        account.identifiers.append(VaultIdentifier(value=extra))
    return True


def list_vault_accounts(db: Session, search: Optional[str] = None) -> List[VaultAccount]:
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
    return query.order_by(VaultAccount.account_category, VaultAccount.account_name).all()


def get_vault_account(db: Session, account_id: int) -> Optional[VaultAccount]:
    return db.query(VaultAccount).filter(VaultAccount.id == account_id).first()


def create_vault_account(db: Session, payload: VaultCreate) -> VaultAccount:
    identifiers = list(dict.fromkeys((v or "").strip() for v in payload.identifiers if (v or "").strip()))
    acc = VaultAccount(
        account_category=payload.account_category,
        account_name=payload.account_name,
        identifier=identifiers[0],
        encrypted_password=encrypt_password(payload.password) if payload.password else "",
        notes=payload.notes,
    )
    for extra in identifiers[1:]:
        acc.identifiers.append(VaultIdentifier(value=extra))
    db.add(acc)
    db.commit()
    db.refresh(acc)
    return acc


def update_vault_account(db: Session, acc: VaultAccount, payload: VaultUpdate) -> bool:
    """Terapkan perubahan. Return False bila identifiers yang dikirim kosong/tidak valid."""
    if payload.account_category is not None:
        acc.account_category = payload.account_category
    if payload.account_name is not None:
        acc.account_name = payload.account_name
    if payload.password:
        acc.encrypted_password = encrypt_password(payload.password)
    if payload.notes is not None:
        acc.notes = payload.notes or None
    if payload.identifiers is not None:
        if not sync_identifiers(acc, payload.identifiers):
            return False
    db.commit()
    return True


def delete_vault_account(db: Session, acc: VaultAccount) -> None:
    db.delete(acc)
    db.commit()


def delete_all_vault_accounts(db: Session) -> int:
    count = db.query(VaultAccount).delete()
    db.commit()
    return count
