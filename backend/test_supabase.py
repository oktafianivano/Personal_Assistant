"""End-to-end test against the real Supabase database. Creates rows prefixed with TEST- then cleans up."""
import os
os.environ["FONNTE_API_TOKEN"] = "dummy-no-send"
os.environ["FONNTE_TARGET_PHONE"] = "628000000000"

from datetime import date, timedelta
from fastapi.testclient import TestClient
import main
from database import SessionLocal
from models import AppUser, Transaction, Wishlist, VaultAccount, ScheduleTask


def cleanup():
    db = SessionLocal()
    try:
        db.query(Transaction).filter(Transaction.title.like("TEST-%")).delete(synchronize_session=False)
        db.query(Wishlist).filter(Wishlist.title.like("TEST-%")).delete(synchronize_session=False)
        db.query(VaultAccount).filter(VaultAccount.account_name.like("TEST-%")).delete(synchronize_session=False)
        db.query(ScheduleTask).filter(ScheduleTask.title.like("TEST-%")).delete(synchronize_session=False)
        db.query(AppUser).filter(AppUser.username == "wpa_test").delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()


def run(c):
    cleanup()
    today = date.today()
    y, m = today.year, today.month

    r = c.post("/api/auth/register", json={"username": "wpa_test", "password": "test123456"})
    print("REGISTER:", r.status_code)
    r = c.post("/api/auth/login", json={"username": "wpa_test", "password": "test123456"})
    tok = r.json()["access_token"]
    H = {"Authorization": f"Bearer {tok}"}
    print("LOGIN:", r.status_code, "| ME:", c.get("/api/auth/me", headers=H).json())

    cats = {x["name"]: x["id"] for x in c.get("/api/finance/categories").json()}
    print("CATEGORIES:", list(cats))

    tx = lambda **kw: c.post("/api/finance/transactions", json=kw).status_code
    print("ADD income:", tx(title="TEST-Gaji", amount=5000000, category_id=cats["Pemasukan"], transaction_date=str(today), expense_type="one_time"))
    print("ADD rutin :", tx(title="TEST-Kos", amount=1000000, category_id=cats["Pengeluaran"], transaction_date=str(today), expense_type="fixed_recurring"))
    print("ADD cicil :", tx(title="TEST-Cicilan", amount=250000, category_id=cats["Pengeluaran"], transaction_date=str(today - timedelta(days=60)), expense_type="installment", tenor_total=3))

    print("SUMMARY:", c.get(f"/api/finance/summary?year={y}&month={m}").json())

    w = c.post("/api/finance/wishlist", json={"title": "TEST-Keyboard", "estimated_price": 500000, "priority": "Perlu"})
    print("WISHLIST add:", w.status_code, "| list:", len(c.get("/api/finance/wishlist").json()))
    c.patch(f"/api/finance/wishlist/{w.json()['id']}/status", json={"status": "purchased"})

    s = c.post("/api/schedules/", json={"title": "TEST-Cuci baju", "item_type": "task", "scheduled_date": str(today)})
    sid = s.json()["id"]
    print("SCHEDULE add:", s.status_code)
    print("STATUS done:", c.patch(f"/api/schedules/{sid}/status", json={"status": "done"}).status_code)
    print("RESCHEDULE :", c.post(f"/api/schedules/{sid}/reschedule", json={"new_date": str(today + timedelta(days=1))}).json())
    print("LIST today :", len(c.get("/api/schedules/", params={"target_date": str(today + timedelta(days=1))}).json()))

    v = c.post("/api/vault/", json={"account_category": "Google", "account_name": "TEST-Gmail", "identifier": "t@t.com", "password": "P@ss!123", "notes": "x"})
    print("VAULT add:", v.status_code)
    vl = c.get("/api/vault/", params={"search": "TEST-"}).json()
    print("VAULT decrypt roundtrip:", vl[0]["password"] == "P@ss!123")

    exp = c.get(f"/api/io/export/excel?year={y}&month={m}")
    print("EXPORT XLSX:", exp.status_code, len(exp.content), "bytes")
    csv = c.get(f"/api/io/export/csv?year={y}&month={m}")
    print("EXPORT CSV:", csv.status_code)

    print("HEALTH:", {k: v for k, v in c.get("/api/system/health").json().items() if k in ("status", "database_connected", "scheduler_running")})

    # cleanup
    c.delete(f"/api/vault/{vl[0]['id']}")
    for t in c.get(f"/api/finance/transactions?year={y}&month={m}").json():
        if t["title"].startswith("TEST-"):
            c.delete(f"/api/finance/transactions/{t['id']}")
    for wl in c.get("/api/finance/wishlist").json():
        if wl["title"].startswith("TEST-"):
            c.delete(f"/api/finance/wishlist/{wl['id']}")
    cleanup()
    print("CLEANUP done")


with TestClient(main.app) as client:
    run(client)
