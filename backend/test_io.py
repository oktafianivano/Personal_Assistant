import io
import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.gettempdir(), "wpa_io_test.db")

from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook
import main


def make_tx_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "Transaksi"
    ws.append(["Judul Transaksi", "Nominal", "Nama Pos", "Tanggal", "Sifat", "Tenor (bulan)", "Tipe Pos"])
    ws.append(["Gaji Desember", 9000000, "Pemasukan", "2026-12-01", "Hanya bulan ini", "", "pemasukan"])
    ws.append(["Bayar Kos", 1600000, "Pengeluaran", "2026-12-01", "Rutin tiap bulan", "", "pengeluaran"])
    ws.append(["Cicilan Motor", 750000, "Cicilan", "2026-09-01", "Cicilan", 12, "pengeluaran"])
    ws.append(["", "", "", "", "", "", ""])
    ws.append(["Salah", "abc", "Pengeluaran", "2026-12-02", "Hanya bulan ini", "", "pengeluaran"])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def make_vault_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "Akun"
    ws.append(["Kategori Akun", "Nama Akun", "Email/Username/No HP", "Password/PIN", "Catatan"])
    ws.append(["Google", "Gmail Utama", "user@gmail.com", "P@ssw0rd!", "akun utama"])
    ws.append(["E-Wallet", "DANA", "08123456789", "123456", ""])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


with TestClient(main.app) as client:
    print("HEALTH:", client.get("/api/system/health").json())
    print("CONFIG:", client.get("/api/system/config").json())

    tpl = client.get("/api/io/template/transactions")
    print("TEMPLATE TX:", tpl.status_code, len(tpl.content), "bytes")

    up = client.post(
        "/api/io/import/transactions",
        files={"file": ("data.xlsx", make_tx_xlsx(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    print("IMPORT TX:", up.json())

    print("SUMMARY DEC:", client.get("/api/finance/summary?year=2026&month=12").json())
    print("SUMMARY OKT:", client.get("/api/finance/summary?year=2026&month=10").json()["total_expense"])

    exp = client.get("/api/io/export/excel?year=2026&month=12")
    print("EXPORT XLSX:", exp.status_code, len(exp.content), "bytes")
    wb = load_workbook(io.BytesIO(exp.content))
    print("  sheets:", wb.sheetnames, "| rows:", wb["Transaksi"].max_row)

    csv_res = client.get("/api/io/export/csv?year=2026&month=12")
    print("EXPORT CSV:", csv_res.status_code, csv_res.text.splitlines()[0])

    vup = client.post(
        "/api/io/import/vault",
        files={"file": ("vault.xlsx", make_vault_xlsx(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    print("IMPORT VAULT:", vup.json())
    vault = client.get("/api/vault/").json()
    print("VAULT LIST:", [(v["account_name"], v["password"]) for v in vault])
