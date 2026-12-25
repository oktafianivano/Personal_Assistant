import os
os.environ["FONNTE_API_TOKEN"] = "dummy-no-send"
os.environ["FONNTE_TARGET_PHONE"] = "628000000000"

from fastapi.testclient import TestClient
import main
from database import SessionLocal
from models import NotificationLog

with TestClient(main.app) as c:
    all_v = c.get("/api/vault/").json()
    print("TOTAL:", len(all_v))
    for v in all_v:
        if len(v["identifiers"]) > 1 or not v["password"]:
            print(" >", v["account_name"], "| ids:", v["identifiers"], "| pw:", "ada" if v["password"] else "KOSONG")

    # cari pakai identifier sekunder (email Whatsapp)
    r = c.get("/api/vault/", params={"search": "apaapp444"}).json()
    print("SEARCH apaapp444 ->", [x["account_name"] for x in r])

    # tambah akun 2 identifier
    created = c.post("/api/vault/", json={
        "account_category": "Pesan",
        "account_name": "TEST-Multi ID",
        "identifiers": ["089900001111", "multi@test.com"],
        "password": "sandi123",
        "notes": "uji multi identifier",
    })
    print("CREATE:", created.status_code)

    # patch: tambah identifier ke akun yang baru dibuat
    found = c.get("/api/vault/", params={"search": "TEST-Multi ID"}).json()[0]
    print("IDS BEFORE:", found["identifiers"])
    p = c.patch(f"/api/vault/{found['id']}", json={
        "identifiers": found["identifiers"] + ["akun-ig-nya"],
        "password": "sandiBaru456",
    })
    print("PATCH:", p.status_code)
    after = c.get("/api/vault/", params={"search": "TEST-Multi ID"}).json()[0]
    print("IDS AFTER:", after["identifiers"], "| pw baru:", after["password"])

    print("DELETE:", c.delete(f"/api/vault/{found['id']}").status_code)

    db = SessionLocal()
    db.query(NotificationLog).filter(NotificationLog.status == "failed").delete()
    db.commit()
    db.close()
    print("OK")
