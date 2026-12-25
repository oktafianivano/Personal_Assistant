import io
import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.gettempdir(), "wpa_preview_test.db")
os.environ["FONNTE_API_TOKEN"] = "dummy"
os.environ["FONNTE_TARGET_PHONE"] = "628000000000"

from fastapi.testclient import TestClient
from openpyxl import Workbook
import main


def headerless_wb():
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    # A, B, C, D, E — tanpa header, kategori hanya di baris pertama tiap grup
    ws.append(["Instagram", "ig ke 1", "contoh_ig_1", "password-contoh-1", "akun ig 1"])
    ws.append([None, "ig ke 2", "contoh_ig_2", "password-contoh-2", "akun ig 2"])
    ws.append(["Tiktok", "tiktok ke 1", "081234567890", "password-contoh-3", "akun tiktok 1"])
    ws.append(["Roblox", "roblox ke 1", "contoh_roblox", "password-contoh-4", "akun roblox 1"])
    ws.append([None, None, "081234567890", "123456", None])  # baris tanpa nama
    ws.append(["Fonnte", "akun fonnte ke 1", "user@example.com", 'contoh catatan: "password-contoh-5"', "akun fonnte 1"])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


with TestClient(main.app) as client:
    data = headerless_wb().getvalue()
    r = client.post(
        "/api/io/preview/vault",
        files={"file": ("vault.xlsx", data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    print("PREVIEW:", r.status_code)
    import json
    print(json.dumps(r.json(), indent=1, ensure_ascii=False))

    r = client.post(
        "/api/io/import/vault",
        files={"file": ("vault.xlsx", data, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    print("IMPORT:", r.json())

    vault = client.get("/api/vault/").json()
    for v in vault:
        print(" ", v["account_category"], "|", v["account_name"], "|", v["identifier"], "|", v["password"])

    d = client.delete("/api/vault/all", params={"confirm": "HAPUS"})
    print("DELETE ALL:", d.json())
