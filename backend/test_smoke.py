"""Local smoke test using SQLite so we can validate endpoints without Supabase."""
import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.gettempdir(), "wpa_test.db")

from fastapi.testclient import TestClient
import main


def run(client):
    print("ROOT:", client.get("/").json())

    # Auth
    r = client.post("/api/auth/register", json={"username": "tester", "password": "rahasia123"})
    print("REGISTER:", r.status_code, r.json())
    r = client.post("/api/auth/login", json={"username": "tester", "password": "rahasia123"})
    print("LOGIN:", r.status_code, r.json().get("token_type"))
    token = r.json()["access_token"]
    print("ME:", client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).json())

    # Categories
    cats = {c["name"]: c["id"] for c in client.get("/api/finance/categories").json()}
    print("CATEGORIES:", len(cats), "items")

    # Transactions
    print("TX income:", client.post("/api/finance/transactions", json={
        "title": "Gaji Desember", "amount": 8000000,
        "category_id": cats["Pemasukan"], "transaction_date": "2026-12-01",
        "expense_type": "one_time"}).json())
    print("TX kos:", client.post("/api/finance/transactions", json={
        "title": "Bayar Kos", "amount": 1500000,
        "category_id": cats["Pengeluaran"], "transaction_date": "2026-12-01",
        "expense_type": "fixed_recurring"}).json())
    print("TX cicilan:", client.post("/api/finance/transactions", json={
        "title": "Cicilan Pinjol", "amount": 500000,
        "category_id": cats["Pengeluaran"], "transaction_date": "2026-10-01",
        "expense_type": "installment", "tenor_total": 6}).json())
    print("TX tabungan:", client.post("/api/finance/transactions", json={
        "title": "Tabungan Desember", "amount": 1000000,
        "category_id": cats["Tabungan"], "transaction_date": "2026-12-01",
        "expense_type": "one_time"}).json())

    print("SUMMARY DEC:", client.get("/api/finance/summary?year=2026&month=12").json())
    print("EXPENSE Jan 2027 (cicilan 6 bln sejak Okt 2026 sudah habis):",
          client.get("/api/finance/summary?year=2027&month=1").json()["total_expense"])

    # Wishlist
    print("WISHLIST:", client.post("/api/finance/wishlist", json={
        "title": "Keyboard Mekanik", "estimated_price": 700000, "priority": "Perlu"}).json())

    # Schedules
    print("SCHEDULE:", client.post("/api/schedules/", json={
        "title": "Cuci baju", "item_type": "task", "scheduled_date": "2026-12-11"}).json())
    print("SCHEDULES:", client.get("/api/schedules/", params={"target_date": "2026-12-11"}).json())
    print("RESCHEDULE:", client.post("/api/schedules/1/reschedule", json={"new_date": "2026-12-12"}).json())

    # Vault
    print("VAULT CREATE:", client.post("/api/vault/", json={
        "account_category": "Google", "account_name": "Gmail Utama",
        "identifier": "user@gmail.com", "password": "P@ssw0rd!", "notes": "akun utama"}).json())
    print("VAULT LIST:", client.get("/api/vault/").json())


with TestClient(main.app) as client:
    run(client)
