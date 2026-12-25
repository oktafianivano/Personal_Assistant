"""Kumpulan router API dengan versi eksplisit.

Struktur:
- ``/api/v1/...``  -> versi resmi (tampil di dokumentasi /docs)
- ``/api/...``     -> alias lama untuk kompatibilitas klien/browser yang
  masih menyimpan URL versi sebelumnya (tidak ditampilkan di /docs).
"""

from fastapi import APIRouter

from app.api.endpoints import auth, finance, io_excel, notifications, schedules, system, vault

API_V1_PREFIX = "/api/v1"
API_LEGACY_PREFIX = "/api"


def _build_router(prefix: str, include_in_schema: bool) -> APIRouter:
    router = APIRouter(prefix=prefix, include_in_schema=include_in_schema)
    router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
    router.include_router(schedules.router, tags=["Schedules & Tasks"])
    router.include_router(finance.router, tags=["Finance & Savings"])
    router.include_router(vault.router, tags=["Account Vault"])
    router.include_router(io_excel.router, tags=["Import / Export Excel"])
    router.include_router(notifications.router, tags=["Notifications & WhatsApp"])
    router.include_router(system.router, tags=["System"])
    return router


api_v1_router = _build_router(API_V1_PREFIX, include_in_schema=True)
api_legacy_router = _build_router(API_LEGACY_PREFIX, include_in_schema=False)
