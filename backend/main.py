from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from routers import schedules, vault, finance, auth, notifications, io_excel, system
from services.scheduler import init_scheduler
from database import engine, SessionLocal
from models import Base, Category
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="Web Personal Assistant API",
    version="1.0.0",
    description="Local-first Web Personal Assistant backend with Supabase PostgreSQL & Fonnte WhatsApp integration."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(schedules.router)
app.include_router(vault.router)
app.include_router(finance.router)
app.include_router(auth.router)
app.include_router(notifications.router)
app.include_router(io_excel.router)
app.include_router(system.router)


def seed_default_categories():
    db = SessionLocal()
    try:
        defaults = [
            ("Pemasukan", "income"),
            ("Pengeluaran", "expense"),
            ("Belanja Bulanan", "expense"),
            ("Skincare", "expense"),
            ("PKT", "expense"),
            ("Tabungan", "savings"),
        ]
        for name, ctype in defaults:
            if not db.query(Category).filter(Category.name == name).first():
                db.add(Category(name=name, category_type=ctype))
        db.commit()
    except Exception as e:
        print(f"Seed categories skipped: {e}")
    finally:
        db.close()


@app.on_event("startup")
def startup_event():
    # Ensure tables exist (safe if already created via SQL editor)
    try:
        Base.metadata.create_all(bind=engine)
        seed_default_categories()
        print("Database tables verified.")
    except Exception as e:
        print(f"Database initialization error: {e}")

    init_scheduler()


@app.get("/api")
def api_root():
    return {
        "status": "online",
        "system": "Web Personal Assistant API",
        "version": "1.0.0",
        "docs": "/docs",
    }


# ---- Serve built PWA (frontend/dist) so it can be opened from the phone on LAN ----
DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

if DIST_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        if full_path.startswith(("api/", "docs", "openapi", "redoc")):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = DIST_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")
else:
    @app.get("/")
    def read_root():
        return {
            "status": "online",
            "system": "Web Personal Assistant API",
            "version": "1.0.0",
            "note": "Build frontend (npm run build) untuk menyajikan Web App dari backend.",
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
