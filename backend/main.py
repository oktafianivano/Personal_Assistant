"""Entry point Web Personal Assistant API (FastAPI)."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import API_V1_PREFIX, api_legacy_router, api_v1_router
from app.config import settings
from app.crud.finance import seed_default_categories
from app.database import Base, SessionLocal, engine
from app.scheduler import init_scheduler, scheduler

DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup & shutdown aplikasi (pengganti on_event yang deprecated)."""
    try:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_default_categories(db)
        finally:
            db.close()
        print("Database tables verified.")
    except Exception as e:
        print(f"Database initialization error: {e}")

    init_scheduler()
    try:
        yield
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)
        print("APScheduler stopped.")


app = FastAPI(
    title="Web Personal Assistant API",
    version="1.0.0",
    description=(
        "Local-first Web Personal Assistant: jadwal & tugas, keuangan, wishlist, "
        "vault akun terenkripsi, impor/ekspor Excel, dan pengingat WhatsApp (Fonnte)."
    ),
    lifespan=lifespan,
)

configured_origins = settings.cors_origins_list
allow_all_origins = not configured_origins or "*" in configured_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all_origins else configured_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Health & info ----------
@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "web-personal-assistant-api",
        "version": app.version,
        "environment": settings.APP_ENV,
    }


@app.get("/api", include_in_schema=False)
def api_root():
    return {
        "status": "online",
        "system": "Web Personal Assistant API",
        "version": app.version,
        "api_base": API_V1_PREFIX,
        "docs": "/docs",
    }


# ---------- API routers (v1 resmi + alias lama /api) ----------
app.include_router(api_v1_router)
app.include_router(api_legacy_router)


# ---------- Sajikan hasil build frontend (frontend/dist) bila ada ----------
if DIST_DIR.is_dir() and (DIST_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.startswith(("api/", "health", "docs", "redoc", "openapi")):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = DIST_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")

else:

    @app.get("/", include_in_schema=False)
    def read_root():
        return {
            "status": "online",
            "system": "Web Personal Assistant API",
            "version": app.version,
            "api_base": API_V1_PREFIX,
            "docs": "/docs",
            "note": "Build frontend (npm run build) untuk menyajikan Web App dari backend.",
        }


if __name__ == "__main__":
    import uvicorn

    dist_ready = DIST_DIR.is_dir() and (DIST_DIR / "assets").is_dir()
    print("")
    print("=" * 62)
    print("  WEB PERSONAL ASSISTANT - BACKEND (FastAPI) sudah berjalan")
    print("=" * 62)
    print("  Buka di browser (klik / copy):")
    print("    - API v1   : http://127.0.0.1:8000/api/v1")
    print("    - Docs API : http://127.0.0.1:8000/docs")
    print("    - Health   : http://127.0.0.1:8000/health")
    if dist_ready:
        print("    - Web App  : http://127.0.0.1:8000  (frontend hasil build)")
    print("")
    print("  Catatan: 0.0.0.0:8000 di log bawah itu alamat bind, JANGAN dibuka.")
    print("  Pakai http://localhost:8000 atau http://127.0.0.1:8000.")
    print("  Tekan CTRL+C di terminal ini untuk mematikan backend.")
    print("=" * 62)
    print("", flush=True)

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
