"""Cek hasil parsing file vaultaccount.xlsx tanpa menyimpan ke database.

Jalankan dari folder backend:  python scripts/check_vault_parse.py
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from openpyxl import load_workbook  # noqa: E402

from app.api.endpoints.io_excel import _parse_vault_workbook  # noqa: E402

wb = load_workbook(BACKEND_DIR.parent / "vaultaccount.xlsx", data_only=True)
mode, rows, errors = _parse_vault_workbook(wb)
print("MODE:", mode, "| AKUN TERBACA:", len(rows), "| ERROR:", len(errors))
for r in rows:
    pw = "YA" if r["password"] else "KOSONG"
    print(
        f"  {r['row']:>2} {r['category'][:12]:<12} {r['name'][:24]:<24} "
        f"{r['identifier'][:30]:<30} pw={pw:<6} {r['notes'] or ''}"
    )
    for w in r["warnings"]:
        print("       !", w)
print("ERRORS:", errors)
