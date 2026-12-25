from openpyxl import load_workbook
from routers.io_excel import _parse_vault_workbook

wb = load_workbook(r"..\vaultaccount.xlsx", data_only=True)
mode, rows, errors = _parse_vault_workbook(wb)
print("MODE:", mode, "| AKUN TERBACA:", len(rows), "| ERROR:", len(errors))
for r in rows:
    pw = "YA" if r["password"] else "KOSONG"
    print(f"  {r['row']:>2} {r['category'][:12]:<12} {r['name'][:24]:<24} {r['identifier'][:30]:<30} pw={pw:<6} {r['notes'] or ''}")
    for w in r["warnings"]:
        print("       !", w)
print("ERRORS:", errors)
