"""Hapus isi vault lalu impor ulang dari file Excel asli (dengan dukungan multi-identifier)."""
from openpyxl import load_workbook
from database import SessionLocal
from models import VaultAccount, VaultIdentifier
from routers.io_excel import _parse_vault_workbook
from services.crypto import encrypt_password, decrypt_password

db = SessionLocal()
try:
    deleted = db.query(VaultAccount).delete()
    wb = load_workbook(r"..\vaultaccount.xlsx", data_only=True)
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
    print("total sekarang:", db.query(VaultAccount).count(), "| identifier tambahan:", db.query(VaultIdentifier).count())
    print()
    for a in db.query(VaultAccount).order_by(VaultAccount.id).all():
        ids = [a.identifier] + [i.value for i in a.identifiers]
        pw = decrypt_password(a.encrypted_password)
        print(f"{a.id:>2} {a.account_category[:12]:<12} {a.account_name[:22]:<22} pw={('YA' if pw else 'KOSONG'):<6} id={ids}")
finally:
    db.close()
