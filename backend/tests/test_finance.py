"""Test keuangan: kategori, transaksi, ringkasan bulanan, wishlist."""

API = "/api/v1"
YEAR = 2031
MONTH = 5


def _summary(client, year, month):
    r = client.get(f"{API}/finance/summary", params={"year": year, "month": month})
    assert r.status_code == 200
    return r.json()


def _categories_by_name(client):
    cats = client.get(f"{API}/finance/categories").json()
    return {c["name"]: c["id"] for c in cats}


def test_default_categories_seeded(client):
    names = set(_categories_by_name(client))
    assert {"Pemasukan", "Pengeluaran", "Belanja Bulanan", "Skincare", "PKT", "Tabungan"} <= names


def test_create_category_validation(client):
    r = client.post(f"{API}/finance/categories", json={"name": "Investasi", "category_type": "savings"})
    assert r.status_code == 201
    assert "id" in r.json()

    r = client.post(f"{API}/finance/categories", json={"name": "Investasi", "category_type": "savings"})
    assert r.status_code == 400
    assert r.json()["detail"] == "Category already exists"

    r = client.post(f"{API}/finance/categories", json={"name": "Aneh", "category_type": "lainnya"})
    assert r.status_code == 400


def test_transaction_validation(client):
    cats = _categories_by_name(client)
    base = {"title": "X", "amount": 1000, "category_id": cats["Pengeluaran"], "transaction_date": "2031-05-01"}

    assert client.post(f"{API}/finance/transactions", json={**base, "expense_type": "ngawur"}).status_code == 400

    r = client.post(f"{API}/finance/transactions", json={**base, "expense_type": "installment"})
    assert r.status_code == 400
    assert r.json()["detail"] == "tenor_total is required for installment"

    r = client.post(
        f"{API}/finance/transactions",
        json={**base, "category_id": 999999, "expense_type": "one_time"},
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Category not found"


def test_summary_and_transactions(client):
    cats = _categories_by_name(client)
    base_may = _summary(client, YEAR, MONTH)
    base_jun = _summary(client, YEAR, MONTH + 1)

    created = []
    payloads = [
        {"title": "TEST-Gaji", "amount": 10_000_000, "category_id": cats["Pemasukan"],
         "transaction_date": "2031-05-01", "expense_type": "one_time"},
        {"title": "TEST-Kos", "amount": 2_000_000, "category_id": cats["Pengeluaran"],
         "transaction_date": "2031-05-01", "expense_type": "fixed_recurring"},
        {"title": "TEST-Cicilan", "amount": 1_000_000, "category_id": cats["Pengeluaran"],
         "transaction_date": "2031-03-01", "expense_type": "installment", "tenor_total": 3},
        {"title": "TEST-Tabungan", "amount": 3_000_000, "category_id": cats["Tabungan"],
         "transaction_date": "2031-05-02", "expense_type": "one_time"},
    ]
    for payload in payloads:
        r = client.post(f"{API}/finance/transactions", json=payload)
        assert r.status_code == 201
        created.append(r.json()["id"])

    may = _summary(client, YEAR, MONTH)
    assert may["total_income"] - base_may["total_income"] == 10_000_000
    assert may["total_expense"] - base_may["total_expense"] == 3_000_000
    assert may["total_savings"] - base_may["total_savings"] == 3_000_000
    assert may["remaining_money"] - base_may["remaining_money"] == 4_000_000
    assert may["days_in_month"] == 31
    assert may["remaining_days"] == 31
    expected_daily = round(may["remaining_money"] / 31, 2)
    assert may["daily_allowance"] == expected_daily
    assert may["weekly_allowance"] == round((may["remaining_money"] / 31) * 7, 2)

    # Juni: cicilan (tenor 3 mulai Maret) sudah habis; hanya kos (fixed recurring) yang tersisa.
    jun = _summary(client, YEAR, MONTH + 1)
    assert jun["total_expense"] - base_jun["total_expense"] == 2_000_000

    # Filter daftar transaksi
    r = client.get(f"{API}/finance/transactions", params={"year": YEAR, "month": MONTH, "expense_type": "installment"})
    assert r.status_code == 200
    titles = [t["title"] for t in r.json()]
    assert "TEST-Cicilan" in titles
    assert "TEST-Gaji" not in titles
    tx = next(t for t in r.json() if t["title"] == "TEST-Cicilan")
    assert tx["category_name"] == "Pengeluaran"
    assert tx["category_type"] == "expense"
    assert tx["tenor_total"] == 3
    assert tx["tenor_current"] == 1
    assert tx["is_active"] is True

    # Hapus transaksi
    assert client.delete(f"{API}/finance/transactions/{created[3]}").status_code == 200
    assert client.delete(f"{API}/finance/transactions/{created[3]}").status_code == 404
    assert _summary(client, YEAR, MONTH)["total_savings"] == base_may["total_savings"]


def test_summary_invalid_month(client):
    r = client.get(f"{API}/finance/summary", params={"year": YEAR, "month": 13})
    assert r.status_code == 400


def test_wishlist_lifecycle(client):
    r = client.post(
        f"{API}/finance/wishlist",
        json={"title": "TEST-Keyboard", "estimated_price": 750000, "priority": "Perlu"},
    )
    assert r.status_code == 201
    item_id = r.json()["id"]

    items = client.get(f"{API}/finance/wishlist").json()
    found = next(w for w in items if w["id"] == item_id)
    assert found == {
        "id": item_id,
        "title": "TEST-Keyboard",
        "estimated_price": 750000.0,
        "priority": "Perlu",
        "status": "pending",
    }

    assert client.patch(f"{API}/finance/wishlist/{item_id}/status", json={"status": "ngawur"}).status_code == 400

    r = client.patch(f"{API}/finance/wishlist/{item_id}/status", json={"status": "purchased"})
    assert r.status_code == 200
    assert r.json()["message"] == "Wishlist status updated to purchased"

    purchased = client.get(f"{API}/finance/wishlist", params={"status_filter": "purchased"}).json()
    assert any(w["id"] == item_id for w in purchased)

    assert client.patch(f"{API}/finance/wishlist/999999/status", json={"status": "pending"}).status_code == 404

    assert client.delete(f"{API}/finance/wishlist/{item_id}").status_code == 200
    assert client.delete(f"{API}/finance/wishlist/{item_id}").status_code == 404
