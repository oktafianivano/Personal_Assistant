"""Fixture pytest: siapkan database SQLite sementara & TestClient sebelum import app."""

import os
import tempfile
from pathlib import Path

TEST_DB_PATH = Path(tempfile.gettempdir()) / "wpa_pytest.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

# Environment HARUS diset sebelum `main` / `app.config` di-import.
os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["APP_SECRET_KEY"] = "test-secret-key-untuk-pytest"
os.environ["VAULT_ENCRYPTION_KEY"] = "test-vault-key-32-karakter-panjang!"
os.environ["FONNTE_API_TOKEN"] = ""
os.environ["FONNTE_TARGET_PHONE"] = ""
os.environ["PAYDAY_DAY"] = "1"
os.environ["PAYDAY_HOUR"] = "8"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(main.app) as c:
        yield c
