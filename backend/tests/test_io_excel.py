"""Test impor/ekspor Excel & CSV, template, dan preview vault."""

import io

from openpyxl import Workbook, load_workbook

API = "/api/v1"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _xlsx(wb: Workbook) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _tx_workbook() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Transaksi"
    ws.append(["Judul Transaksi", "Nominal", "Nama Pos", "Tanggal", "Sifat", "Tenor (bulan)", "Tipe Pos"])
    ws.append(["TEST-IO-Gaji", 9000000, "TEST-IO-Pos Masuk", "2032-09-01", "Hanya bulan ini", "", "pemasukan"])
    ws.append(["TEST-IO-Belanja", 1500000, "TEST-IO-Pos Keluar", "2032-09-02", "Hanya bulan ini", "", "pengeluaran"])
    ws.append(["", "", "", "", "", "", ""])
    ws.append(["TEST-IO-Salah", "abc", "TEST-IO-Pos Keluar", "2032-09-02", "Hanya bulan ini", "", "pengeluaran"])
    return _xlsx(wb)


def _vault_header_workbook() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Akun"
    ws.append(["Kategori Akun", "Nama Akun", "Email/Username/No HP", "Password/PIN", "Catatan"])
    ws.append(["Google", "TEST-IO-Gmail", "io_gmail@example.com", "pass-gmail", "akun utama"])
    ws.append(["E-Wallet", "TEST-IO-DANA", "081200000003", "123456", ""])
    return _xlsx(wb)


def _vault_positional_workbook() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(["Media Sosial", "TEST-IO-IG", "test_io_ig", "pass-ig", "akun ig"])
    ws.append([None, "TEST-IO-TikTok", "test_io_tt", "pass-tt", None])
    ws.append([None, "TEST-IO-Multi", "081200000002", "pass-multi", "catatan multi"])
    return _xlsx(wb)


def test_templates(client):
    for path, filename in (
        ("/io/template/transactions", "template-transaksi.xlsx"),
        ("/io/template/vault", "template-vault.xlsx"),
    ):
        r = client.get(f"{API}{path}")
        assert r.status_code == 200
        assert r.headers["content-type"].startswith(XLSX_MIME)
        assert filename in r.headers["content-disposition"]
        wb = load_workbook(io.BytesIO(r.content))
        assert wb.sheetnames


def test_import_transactions(client):
    r = client.post(
        f"{API}/io/import/transactions",
        files={"file": ("data.xlsx", _tx_workbook(), XLSX_MIME)},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["imported"] == 2
    assert body["skipped"] >= 1
    assert any("nominal tidak valid" in e for e in body["errors"])
    assert len(body["errors"]) >= 1

    txs = client.get(f"{API}/finance/transactions", params={"year": 2032, "month": 9}).json()
    titles = {t["title"] for t in txs}
    assert {"TEST-IO-Gaji", "TEST-IO-Belanja"} <= titles
    assert "TEST-IO-Salah" not in titles


def test_import_transactions_rejects_non_xlsx(client):
    r = client.post(
        f"{API}/io/import/transactions",
        files={"file": ("data.txt", b"bukan excel", "text/plain")},
    )
    assert r.status_code == 400


def test_export_excel_and_csv(client):
    r = client.get(f"{API}/io/export/excel", params={"year": 2032, "month": 9})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith(XLSX_MIME)
    wb = load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames == ["Transaksi", "Ringkasan"]
    titles = [row[0] for row in wb["Transaksi"].iter_rows(min_row=2, values_only=True)]
    assert "TEST-IO-Gaji" in titles
    assert "TEST-IO-Belanja" in titles
    ringkasan = {row[0]: row[1] for row in wb["Ringkasan"].iter_rows(min_row=2, values_only=True)}
    assert ringkasan["Periode"] == "09/2032"

    r = client.get(f"{API}/io/export/csv", params={"year": 2032, "month": 9})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    first_line = r.text.lstrip("\ufeff").splitlines()[0]
    assert first_line == "Tanggal;Judul;Pos;Tipe Pos;Sifat;Nominal"
    assert "TEST-IO-Gaji" in r.text


def test_preview_vault_positional(client):
    r = client.post(
        f"{API}/io/preview/vault",
        files={"file": ("vault.xlsx", _vault_positional_workbook(), XLSX_MIME)},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "positional"
    assert body["total_read"] == 3
    assert body["ready"] == 3
    assert body["without_password"] == 0
    preview = {p["name"]: p for p in body["preview"]}
    assert preview["TEST-IO-IG"]["identifier"] == "test_io_ig"
    assert preview["TEST-IO-IG"]["password_masked"] == "•" * len("pass-ig")
    assert "pass-ig" not in str(body["preview"])


def test_import_vault_header_and_positional(client):
    r = client.post(
        f"{API}/io/import/vault",
        files={"file": ("vault.xlsx", _vault_header_workbook(), XLSX_MIME)},
    )
    assert r.status_code == 200
    assert r.json()["mode"] == "header"
    assert r.json()["imported"] == 2

    r = client.post(
        f"{API}/io/import/vault",
        files={"file": ("vault.xlsx", _vault_positional_workbook(), XLSX_MIME)},
    )
    assert r.status_code == 200
    assert r.json()["mode"] == "positional"
    assert r.json()["imported"] == 3

    accounts = {a["account_name"]: a for a in client.get(f"{API}/vault/", params={"search": "TEST-IO"}).json()}
    assert {"TEST-IO-Gmail", "TEST-IO-DANA", "TEST-IO-IG", "TEST-IO-TikTok", "TEST-IO-Multi"} <= set(accounts)
    assert accounts["TEST-IO-Gmail"]["password"] == "pass-gmail"
    assert accounts["TEST-IO-TikTok"]["password"] == "pass-tt"
    assert accounts["TEST-IO-IG"]["account_category"] == "Media Sosial"
