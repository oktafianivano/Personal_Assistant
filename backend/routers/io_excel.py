import io
import re
import csv
from datetime import date, datetime
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from database import get_db
from models import Category, Transaction, VaultAccount, VaultIdentifier
from services.crypto import encrypt_password

router = APIRouter(prefix="/api/io", tags=["Import / Export Excel"])

TIPE_POS = {"pemasukan": "income", "pengeluaran": "expense", "tabungan": "savings", "income": "income", "expense": "expense", "savings": "savings"}
SIFAT = {
    "sekali pakai": "one_time", "hanya bulan ini": "one_time", "one_time": "one_time",
    "rutin": "fixed_recurring", "rutin tiap bulan": "fixed_recurring", "fixed_recurring": "fixed_recurring",
    "cicilan": "installment", "cicilan / tenor": "installment", "installment": "installment",
}


def _header_style(ws, headers: List[str]):
    ws.append(headers)
    for idx, _ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=idx)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2745E0")
        cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions[get_column_letter(idx)].width = 24


def _parse_date(value) -> Optional[date]:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _norm(text) -> str:
    return str(text or "").strip().lower()


def _col_map(ws) -> dict:
    """Map normalized header name -> column index (1-based)."""
    mapping = {}
    for cell in ws[1]:
        if cell.value:
            mapping[_norm(cell.value)] = cell.column
    def find(*keywords):
        for key, idx in mapping.items():
            for kw in keywords:
                if kw in key:
                    return idx
        return None
    return {
        "title": find("judul", "nama transaksi", "keterangan"),
        "amount": find("nominal", "jumlah", "amount"),
        "category": find("pos", "kategori", "category"),
        "date": find("tanggal", "date"),
        "sifat": find("sifat", "tipe pengeluaran"),
        "tenor": find("tenor"),
        "tipe_pos": find("tipe pos", "jenis pos"),
        "notes": find("catatan", "notes"),
    }


# ---------------- Templates ----------------
@router.get("/template/transactions")
def template_transactions():
    wb = Workbook()
    ws = wb.active
    ws.title = "Transaksi"
    _header_style(ws, ["Judul Transaksi", "Nominal", "Nama Pos", "Tanggal", "Sifat", "Tenor (bulan)", "Tipe Pos"])
    ws.append(["Gaji Desember", 8000000, "Pemasukan", "2026-12-01", "Hanya bulan ini", "", "pemasukan"])
    ws.append(["Bayar Kos", 1500000, "Pengeluaran", "2026-12-01", "Rutin tiap bulan", "", "pengeluaran"])
    ws.append(["Cicilan Pinjol", 500000, "Pengeluaran", "2026-10-01", "Cicilan", 6, "pengeluaran"])

    ref = wb.create_sheet("Panduan")
    _header_style(ref, ["Kolom", "Nilai yang diterima"])
    for row in [
        ["Sifat", "Hanya bulan ini / Rutin tiap bulan / Cicilan"],
        ["Tipe Pos", "pemasukan / pengeluaran / tabungan"],
        ["Nama Pos", "Boleh pos baru, akan dibuat otomatis"],
        ["Tanggal", "Format YYYY-MM-DD atau DD/MM/YYYY"],
        ["Tenor (bulan)", "Wajib diisi jika Sifat = Cicilan"],
    ]:
        ref.append(row)

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=template-transaksi.xlsx"},
    )


@router.get("/template/vault")
def template_vault():
    wb = Workbook()
    ws = wb.active
    ws.title = "Akun"
    _header_style(ws, ["Kategori Akun", "Nama Akun", "Email/Username/No HP", "Password/PIN", "Catatan"])
    ws.append(["Google", "Gmail Utama", "user@gmail.com", "password-contoh", "akun utama"])
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=template-vault.xlsx"},
    )


# ---------------- Import ----------------
@router.post("/import/transactions")
async def import_transactions(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="File harus berformat .xlsx")

    try:
        wb = load_workbook(io.BytesIO(await file.read()), data_only=True)
    except Exception:
        raise HTTPException(status_code=400, detail="File Excel tidak bisa dibaca")

    ws = wb["Transaksi"] if "Transaksi" in wb.sheetnames else wb.active
    cols = _col_map(ws)
    if not cols["title"] or not cols["amount"]:
        raise HTTPException(status_code=400, detail="Header wajib tidak ditemukan (Judul Transaksi & Nominal). Gunakan template.")

    imported, skipped, errors = 0, 0, []

    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not row or all(v in (None, "") for v in row):
            continue

        def cell(key):
            idx = cols.get(key)
            return row[idx - 1] if idx and idx - 1 < len(row) else None

        title = str(cell("title") or "").strip()
        amount_raw = cell("amount")
        date_val = _parse_date(cell("date"))

        if not title or amount_raw in (None, ""):
            skipped += 1
            errors.append(f"Baris {row_idx}: judul/nominal kosong")
            continue
        try:
            amount = float(str(amount_raw).replace("Rp", "").replace(".", "").replace(",", ".").strip())
        except ValueError:
            skipped += 1
            errors.append(f"Baris {row_idx}: nominal tidak valid ({amount_raw})")
            continue
        if amount <= 0 or not date_val:
            skipped += 1
            errors.append(f"Baris {row_idx}: nominal harus > 0 dan tanggal wajib valid")
            continue

        tipe_pos = TIPE_POS.get(_norm(cell("tipe_pos")), None)
        cat_name = str(cell("category") or "").strip()
        if not tipe_pos:
            low = cat_name.lower()
            tipe_pos = "income" if "masuk" in low else "savings" if "tabung" in low else "expense"

        category = None
        if cat_name:
            category = db.query(Category).filter(Category.name.ilike(cat_name)).first()
            if not category:
                category = Category(name=cat_name, category_type=tipe_pos)
                db.add(category)
                db.flush()

        sifat_raw = _norm(cell("sifat"))
        expense_type = SIFAT.get(sifat_raw, "one_time")
        tenor_raw = cell("tenor")
        tenor = None
        if expense_type == "installment":
            try:
                tenor = int(float(str(tenor_raw).replace(",", ".")))
            except (TypeError, ValueError):
                skipped += 1
                errors.append(f"Baris {row_idx}: cicilan butuh kolom Tenor (bulan)")
                continue
            if tenor < 1:
                skipped += 1
                errors.append(f"Baris {row_idx}: tenor minimal 1 bulan")
                continue

        db.add(Transaction(
            title=title,
            amount=amount,
            category_id=category.id if category else None,
            transaction_date=date_val,
            expense_type=expense_type,
            tenor_total=tenor,
            tenor_current=1 if expense_type == "installment" else None,
            is_active=True,
        ))
        imported += 1

    db.commit()
    return {"imported": imported, "skipped": skipped, "errors": errors[:20]}


CODE_MARKERS = (
    "return ", "def ", "print(", "input(", "if ", "for ", "try :", "try:", "select ",
    "import ", "var ", "function ", "console.log", "<?", "== ",
)


def _looks_like_code(value: str) -> bool:
    low = value.lower()
    return any(marker in low for marker in CODE_MARKERS)


def _is_identifier_like(value: str) -> bool:
    """Email, nomor HP, atau username: tanpa spasi dan tidak terlalu panjang."""
    v = value.strip()
    if not v or len(v) > 64:
        return False
    return not any(ch.isspace() for ch in v)


def _identifier_notes(values):
    """Identifier yang isinya kalimat (mis. 'login by shoppe account') dipindah ke catatan."""
    return [f"Bisa juga {v}" for v in values]


def _parse_vault_workbook(wb):
    """Parse vault workbook dengan dukungan baris gabungan (merged cells).

    Satu akun bisa memakai >1 baris (merged). Baris lanjutan yang kolom Nama-nya kosong
    dianggap bagian dari akun di atasnya: identifier/password tambahan masuk ke catatan.
    Mendukung file dengan header template maupun layout posisional A-E.
    """
    ws = wb["Akun"] if "Akun" in wb.sheetnames else wb.active
    headers = [_norm(c.value) for c in ws[1]]

    def idx(*keywords):
        for i, h in enumerate(headers):
            for kw in keywords:
                if kw and kw in h:
                    return i
        return None

    i_cat, i_name = idx("kategori"), idx("nama akun", "nama")
    i_ident, i_pass = idx("identifier", "email", "username", "no hp"), idx("password", "pin", "sandi")
    i_notes = idx("catatan", "notes")

    has_header = i_name is not None and i_ident is not None and i_pass is not None
    mode = "header" if has_header else "positional"

    if mode == "positional":
        i_cat, i_name, i_ident, i_pass, i_notes = 0, 1, 2, 3, 4
        first_line = " ".join(_norm(c.value) for c in ws[1])
        if any(k in first_line for k in ("kategori", "nama akun", "password", "identifier", "sandi", "email")):
            data_start = 2
        else:
            data_start = 1
    else:
        data_start = 2

    groups = []
    current = None

    for row_idx, row in enumerate(ws.iter_rows(min_row=data_start, values_only=True), start=data_start):
        if not row or all(v in (None, "") for v in row):
            continue

        def get(i):
            return row[i] if i is not None and i < len(row) else None

        def clean(v):
            return str(v).strip() if v not in (None, "") else ""

        cat, name = clean(get(i_cat)), clean(get(i_name))
        ident, pwd = clean(get(i_ident)), clean(get(i_pass))
        note = clean(get(i_notes))

        if name:
            current = {
                "row": row_idx,
                "rows": [row_idx],
                "category": cat,
                "name": name,
                "identifiers": [],
                "passwords": [],
                "notes": [],
            }
            groups.append(current)
        elif current is not None:
            current["rows"].append(row_idx)
            if cat and not current["category"]:
                current["category"] = cat
        else:
            if not ident and not pwd:
                continue  # baris nyasar tanpa data akun
            current = {
                "row": row_idx,
                "rows": [row_idx],
                "category": cat,
                "name": "",
                "identifiers": [],
                "passwords": [],
                "notes": [],
            }
            groups.append(current)

        if ident:
            current["identifiers"].append(ident)
        if pwd:
            current["passwords"].append(pwd)
        if note:
            current["notes"].append(note)

    rows, errors = [], []
    last_category = ""

    for g in groups:
        cat = g["category"] or last_category or "Lainnya"
        last_category = cat

        identifiers_all = list(dict.fromkeys(g["identifiers"]))
        identifiers = [v for v in identifiers_all if _is_identifier_like(v)]
        sentence_ids = [v for v in identifiers_all if not _is_identifier_like(v)]
        if not identifiers and identifiers_all:
            identifiers = [identifiers_all[0]]
            sentence_ids = identifiers_all[1:]

        passwords = list(dict.fromkeys(g["passwords"]))

        ident = identifiers[0] if identifiers else ""
        pwd = passwords[0] if passwords else ""
        extra_pw = passwords[1:]

        notes_parts = list(dict.fromkeys(g["notes"]))
        notes_parts.extend(_identifier_notes(sentence_ids))
        if extra_pw:
            notes_parts.append("Info tambahan: " + " | ".join(extra_pw))
        if len(g["rows"]) > 1:
            notes_parts.append(f"Baris Excel: {g['rows'][0]}-{g['rows'][-1]}")

        name = g["name"]
        warnings = []
        if not name:
            name = ident[:40] if ident else f"Akun baris {g['row']}"
            warnings.append("nama akun kosong di Excel")
        if not ident:
            warnings.append("identifier kosong")
        if not pwd:
            warnings.append("password kosong di Excel — perlu diisi manual")

        if not ident and not pwd:
            errors.append(f"Baris {g['row']}: tanpa identifier & password, dilewati")
            continue

        rows.append({
            "row": g["row"],
            "rows": g["rows"],
            "category": cat,
            "name": name,
            "identifier": ident,
            "identifiers": identifiers,
            "password": pwd,
            "notes": " · ".join(notes_parts) or None,
            "warnings": warnings,
        })

    return mode, rows, errors


async def _read_workbook(file: UploadFile):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="File harus berformat .xlsx")
    try:
        return load_workbook(io.BytesIO(await file.read()), data_only=True)
    except Exception:
        raise HTTPException(status_code=400, detail="File Excel tidak bisa dibaca")


@router.post("/preview/vault")
async def preview_vault(file: UploadFile = File(...)):
    """Dry-run: tampilkan hasil pembacaan file sebelum benar-benar disimpan."""
    wb = await _read_workbook(file)
    mode, rows, errors = _parse_vault_workbook(wb)
    warnings = [
        {"row": r["row"], "name": r["name"], "issues": r["warnings"]}
        for r in rows if r["warnings"]
    ]
    return {
        "mode": mode,
        "total_read": len(rows),
        "ready": len([r for r in rows if r["identifier"]]),
        "without_password": len([r for r in rows if r["identifier"] and not r["password"]]),
        "with_multiple_identifiers": len([r for r in rows if len(r.get("identifiers", [])) > 1]),
        "skipped_rows": errors[:20],
        "warning_count": len(warnings),
        "warnings": warnings[:50],
        "preview": [
            {
                "row": r["row"],
                "rows": r["rows"],
                "category": r["category"],
                "name": r["name"],
                "identifier": r["identifier"],
                "identifiers": r.get("identifiers", []),
                "password_masked": ("•" * min(len(r["password"]), 8)) or "(kosong)",
                "notes": r["notes"],
            }
            for r in rows[:60]
        ],
    }


@router.post("/import/vault")
async def import_vault(file: UploadFile = File(...), db: Session = Depends(get_db)):
    wb = await _read_workbook(file)
    mode, rows, errors = _parse_vault_workbook(wb)

    imported, skipped = 0, 0
    for r in rows:
        if not r["identifier"]:
            skipped += 1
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
    return {
        "mode": mode,
        "imported": imported,
        "skipped": skipped,
        "skipped_rows": errors[:20],
    }


# ---------------- Export ----------------
def _collect(db: Session, year: int, month: int):
    from routers.finance import applies_to_month  # reuse single source of truth
    txs = db.query(Transaction).all()
    return [t for t in txs if applies_to_month(t, year, month)]


@router.get("/export/excel")
def export_excel(year: int, month: int, db: Session = Depends(get_db)):
    txs = _collect(db, year, month)
    wb = Workbook()
    ws = wb.active
    ws.title = "Transaksi"
    _header_style(ws, ["Judul Transaksi", "Nominal", "Nama Pos", "Tipe Pos", "Tanggal", "Sifat", "Tenor", "Status"])

    total_in = total_out = total_sav = 0.0
    for t in txs:
        ctype = t.category.category_type if t.category else "expense"
        amount = float(t.amount)
        if ctype == "income":
            total_in += amount
        elif ctype == "savings":
            total_sav += amount
        else:
            total_out += amount
        ws.append([
            t.title,
            amount,
            t.category.name if t.category else "Tanpa Pos",
            {"income": "Pemasukan", "expense": "Pengeluaran", "savings": "Tabungan"}.get(ctype, ctype),
            t.transaction_date.isoformat(),
            {"one_time": "Hanya bulan ini", "fixed_recurring": "Rutin tiap bulan", "installment": "Cicilan"}[t.expense_type],
            t.tenor_total or "",
            "Aktif" if t.is_active else "Nonaktif",
        ])

    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=2).number_format = '#,##0'

    ring = wb.create_sheet("Ringkasan")
    _header_style(ring, ["Keterangan", "Nilai"])
    for label, value in [
        ("Periode", f"{month:02d}/{year}"),
        ("Total Pemasukan", total_in),
        ("Total Pengeluaran", total_out),
        ("Total Tabungan", total_sav),
        ("Sisa Uang", total_in - total_out - total_sav),
    ]:
        ring.append([label, value])

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=rekap-{year}-{month:02d}.xlsx"},
    )


@router.get("/export/csv")
def export_csv(year: int, month: int, db: Session = Depends(get_db)):
    txs = _collect(db, year, month)
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(["Tanggal", "Judul", "Pos", "Tipe Pos", "Sifat", "Nominal"])
    for t in txs:
        ctype = t.category.category_type if t.category else "expense"
        writer.writerow([
            t.transaction_date.isoformat(),
            t.title,
            t.category.name if t.category else "Tanpa Pos",
            ctype,
            t.expense_type,
            f"{float(t.amount):.2f}",
        ])
    data = ("\ufeff" + buffer.getvalue()).encode("utf-8")
    return StreamingResponse(
        io.BytesIO(data),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=rekap-{year}-{month:02d}.csv"},
    )
