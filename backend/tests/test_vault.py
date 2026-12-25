"""Test vault akun: enkripsi, multi identifier, pencarian, update, hapus."""

from app.database import SessionLocal
from app.models import VaultAccount
from app.services.crypto import decrypt_password

API = "/api/v1"


def _search(client, term):
    r = client.get(f"{API}/vault/", params={"search": term})
    assert r.status_code == 200
    return r.json()


def test_vault_create_search_update_delete(client):
    r = client.post(
        f"{API}/vault/",
        json={
            "account_category": "Google",
            "account_name": "TEST-VAULT-Gmail",
            "identifiers": [" 081200000001 ", "vault1@example.com", "081200000001"],
            "password": "Rahasia!123",
            "notes": "akun uji",
        },
    )
    assert r.status_code == 201
    account_id = r.json()["id"]

    # Password tersimpan terenkripsi di database (bukan plaintext)
    db = SessionLocal()
    try:
        row = db.query(VaultAccount).filter(VaultAccount.id == account_id).first()
        assert row is not None
        assert row.encrypted_password != "Rahasia!123"
        assert decrypt_password(row.encrypted_password) == "Rahasia!123"
    finally:
        db.close()

    # Bisa dicari lewat identifier utama maupun identifier sekunder;
    # duplikat identifier dibuang otomatis.
    found = _search(client, "vault1@example.com")
    acc = next(a for a in found if a["id"] == account_id)
    assert acc["identifier"] == "081200000001"
    assert acc["identifiers"] == ["081200000001", "vault1@example.com"]
    assert acc["password"] == "Rahasia!123"
    assert acc["notes"] == "akun uji"

    # Update password & tambah identifier
    r = client.patch(
        f"{API}/vault/{account_id}",
        json={"identifiers": acc["identifiers"] + ["akun-tambahan"], "password": "RahasiaBaru!456"},
    )
    assert r.status_code == 200
    updated = next(a for a in _search(client, "TEST-VAULT-Gmail") if a["id"] == account_id)
    assert updated["identifiers"] == ["081200000001", "vault1@example.com", "akun-tambahan"]
    assert updated["password"] == "RahasiaBaru!456"

    # Identifiers kosong ditolak
    r = client.patch(f"{API}/vault/{account_id}", json={"identifiers": []})
    assert r.status_code == 400
    assert r.json()["detail"] == "Minimal satu identifier diperlukan"

    # Hapus
    assert client.delete(f"{API}/vault/{account_id}").status_code == 200
    assert _search(client, "TEST-VAULT-Gmail") == []
    assert client.delete(f"{API}/vault/{account_id}").status_code == 404
    assert client.patch(f"{API}/vault/{account_id}", json={"notes": "x"}).status_code == 404


def test_vault_create_requires_identifier(client):
    r = client.post(
        f"{API}/vault/",
        json={"account_category": "Google", "account_name": "Tanpa ID", "identifiers": ["   "], "password": "x"},
    )
    assert r.status_code == 422


def test_vault_delete_all_requires_confirmation(client):
    assert client.delete(f"{API}/vault/all").status_code == 422
    r = client.delete(f"{API}/vault/all", params={"confirm": "SALAH"})
    assert r.status_code == 400
    assert "HAPUS" in r.json()["detail"]
