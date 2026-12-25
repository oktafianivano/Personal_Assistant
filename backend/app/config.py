"""Konfigurasi aplikasi berbasis environment (pydantic-settings).

Semua nilai rahasia dibaca dari backend/.env atau environment variable
(environment variable selalu menang atas isi .env).
"""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    # === Application ===
    APP_ENV: str = "development"  # development | testing | production
    TIMEZONE: str = "Asia/Jakarta"

    # === Database (Supabase PostgreSQL) ===
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/postgres"

    # === Security ===
    # Dipakai untuk menandatangani token login (HMAC-SHA256).
    APP_SECRET_KEY: str = "change-me"
    # Dipakai untuk enkripsi AES-256-GCM password vault (minimal 32 karakter).
    VAULT_ENCRYPTION_KEY: str = "default-insecure-key-change-me-32b"
    # Masa berlaku token login (hari).
    TOKEN_TTL_DAYS: int = 7

    # === WhatsApp Gateway (Fonnte) ===
    FONNTE_API_TOKEN: str = ""
    FONNTE_TARGET_PHONE: str = ""
    FONNTE_API_URL: str = "https://api.fonnte.com/send"

    # === Jadwal pengingat (tanggal muda / gajian) ===
    PAYDAY_DAY: int = 1
    PAYDAY_HOUR: int = 8

    # === CORS ===
    # Pisahkan dengan koma, contoh: http://localhost:5173,http://192.168.1.10:5173
    # "*" = izinkan semua origin (memudahkan akses LAN / development).
    CORS_ORIGINS: str = "*"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    @field_validator("APP_ENV")
    @classmethod
    def validate_app_env(cls, value: str) -> str:
        value = value.strip().lower()
        if value == "test":
            return "testing"
        allowed = {"development", "testing", "production"}
        if value not in allowed:
            raise ValueError("APP_ENV must be development, testing, or production")
        return value

    @field_validator("PAYDAY_DAY")
    @classmethod
    def validate_payday_day(cls, value: int) -> int:
        if not 1 <= value <= 28:
            raise ValueError("PAYDAY_DAY must be between 1 and 28")
        return value

    @field_validator("PAYDAY_HOUR")
    @classmethod
    def validate_payday_hour(cls, value: int) -> int:
        if not 0 <= value <= 23:
            raise ValueError("PAYDAY_HOUR must be between 0 and 23")
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]

    @property
    def whatsapp_configured(self) -> bool:
        return bool(self.FONNTE_API_TOKEN and self.FONNTE_TARGET_PHONE)


settings = Settings()
