"""Test kompatibilitas alias /api (legacy) dan versi resmi /api/v1."""

V1 = "/api/v1"
LEGACY = "/api"


def test_legacy_and_v1_return_same_categories(client):
    assert client.get(f"{V1}/finance/categories").json() == client.get(f"{LEGACY}/finance/categories").json()


def test_legacy_alias_works_for_notifications(client):
    r = client.get(f"{LEGACY}/notifications/logs")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_openapi_only_documents_v1(client):
    spec = client.get("/openapi.json").json()
    paths = spec["paths"]
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/finance/summary" in paths
    assert "/api/v1/schedules/" in paths
    assert "/api/auth/login" not in paths
    assert "/api/finance/summary" not in paths


def test_unknown_api_path_returns_404(client):
    assert client.get(f"{V1}/tidak-ada").status_code == 404
    assert client.get(f"{LEGACY}/tidak-ada").status_code == 404
