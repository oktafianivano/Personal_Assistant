"""Hapus isi vault lalu impor ulang dari file Excel asli (dengan dukungan multi-identifier).

Jalankan dari folder backend:  python scripts/import_vault_real.py
PERINGATAN: script ini menghapus seluruh isi tabel vault_accounts terlebih dahulu.
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from openpyxl import load_workbook  # noqa: E402

from app.api.endpoints.io_excel import _parse_vault_workbook  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import VaultAccount, VaultIdentifier  # noqa: E402
from app.services.crypto import decrypt_password, encrypt_password  # noqa: E402

db = SessionLocal()
try:
    deleted = db.query(VaultAccount).delete()
    wb = load_workbook(BACKEND_DIR.parent / "vaultaccount.xlsx", data_only=True)
    mode, rows, errors = _parse_vault_workbook(wb)

    imported = 0
    for r in rows:
        if not r["identifier"]:
            continue
        acc = VaultAccount(
            account_category=r["category"],
            account_name=r["name"],
            identifier=r["identifier"],
            encrypted_password=encrypt_password(r["password"]) if r["password"] else "",
            notes=r["notes"],
        )
        for extra in r.get("identifiers", [])[1:]:
            acc.identifiers.append(VaultIdentifier(value=extra))
        db.add(acc)
        imported += 1
    db.commit()

    print("dihapus:", deleted, "| mode:", mode, "| diimpor:", imported, "| errors:", errors)
    print(
        "total sekarang:",
        db.query(VaultAccount).count(),
        "| identifier tambahan:",
        db.query(VaultIdentifier).count(),
    )
    print()
    for a in db.query(VaultAccount).order_by(VaultAccount.id).all():
        ids = [a.identifier] + [i.value for i in a.identifiers]
        pw = decrypt_password(a.encrypted_password)
        print(
            f"{a.id:>2} {a.account_category[:12]:<12} {a.account_name[:22]:<22} "
            f"pw={('YA' if pw else 'KOSONG'):<6} id={ids}"
        )
finally:
    db.close()
