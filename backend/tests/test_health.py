"""Test health check, info root, dan konfigurasi publik."""

API = "/api/v1"


def test_top_level_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["service"] == "web-personal-assistant-api"
    assert body["environment"] == "testing"


def test_api_root_info(client):
    r = client.get("/api")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "online"
    assert body["api_base"] == API


def test_system_health_v1(client):
    r = client.get(f"{API}/system/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database_connected"] is True
    assert body["scheduler_running"] is True
    job_ids = {job["id"] for job in body["jobs"]}
    assert {"morning_briefing_job", "evening_evaluation_job", "payday_job"} <= job_ids
    assert body["payday"] == {"day": 1, "hour": 8}


def test_system_config(client):
    r = client.get(f"{API}/system/config")
    assert r.status_code == 200
    assert r.json() == {
        "timezone": "Asia/Jakarta",
        "payday_day": 1,
        "payday_hour": 8,
        "whatsapp_configured": False,
    }


def test_docs_available_in_non_production(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
