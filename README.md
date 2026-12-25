# Web Personal Assistant

Local-first personal assistant: Web App (PWA) untuk input & kelola, WhatsApp (Fonnte) untuk pengingat otomatis, database Supabase PostgreSQL.

## Struktur Project

```
backend/            FastAPI + SQLAlchemy + APScheduler
  routers/          schedules, finance, vault, auth, notifications
  services/         scheduler (catch-up & anti-duplicate), fonnte, crypto (AES-256-GCM)
  models.py         skema tabel
  database.py       koneksi database
  .env              konfigurasi rahasia (JANGAN di-commit)
frontend/           React + Vite + TypeScript + Tailwind + PWA
  src/pages/        Dashboard, Jadwal, Keuangan, Wishlist, Vault, Notifikasi
start-assistant.bat launcher sekali klik (Windows)
```

## Setup

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Isi `backend/.env`:

```env
DATABASE_URL=postgresql://postgres:PASSWORD@db.PROJECT_REF.supabase.co:5432/postgres
FONNTE_API_TOKEN=token_dari_fonnte
FONNTE_TARGET_PHONE=628xxxxxxxxxx
VAULT_ENCRYPTION_KEY=ganti-dengan-kunci-acak-panjang-min-32-karakter
APP_SECRET_KEY=ganti-dengan-kunci-acak-lain
```

> Jika koneksi direct `db.<ref>.supabase.co` gagal (ISP IPv4-only) atau project ref sulit diprediksi,
> pakai **Session Pooler** (yang dipakai project ini):
> `postgresql://postgres.<ref>:PASSWORD@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres`
> Salin dari Supabase Dashboard → Project Settings → Database → Connection string.

Jalankan:

```bash
python main.py
```

- API docs: http://127.0.0.1:8000/docs
- Tabel database dibuat otomatis saat startup (`create_all`, aman bila sudah ada).

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Buka http://localhost:5173 → daftar akun pertama → login.

### 3. Sekali klik

Jalankan `start-assistant.bat` (menyalakan backend + frontend + membuka browser).

## Modul & Endpoint Utama

| Modul | Endpoint |
|---|---|
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` |
| Jadwal/Tugas | `GET/POST /api/schedules/`, `PATCH /api/schedules/{id}/status`, `POST /api/schedules/{id}/reschedule` |
| Keuangan | `GET /api/finance/summary`, `GET/POST/DELETE /api/finance/transactions`, `/api/finance/categories` |
| Wishlist | `GET/POST /api/finance/wishlist`, `PATCH /api/finance/wishlist/{id}/status` |
| Vault | `GET/POST /api/vault/`, `DELETE /api/vault/{id}` (password terenkripsi) |
| Excel | `GET /api/io/template/transactions`, `/api/io/template/vault`, `POST /api/io/import/transactions`, `/api/io/import/vault`, `GET /api/io/export/excel`, `/api/io/export/csv` |
| Notifikasi | `GET /api/notifications/logs`, `POST /api/notifications/test`, `/send/morning-briefing`, `/send/evening-evaluation`, `/send/payday`, `/catch-up` |
| Sistem | `GET /api/system/health`, `GET /api/system/config` |

## Logika Scheduler

- 07:00 Daily Briefing, 17:00 Evaluasi Sore, tanggal muda (`PAYDAY_DAY`, default 1) pukul `PAYDAY_HOUR` (default 08.00) — zona Asia/Jakarta.
- **Startup catch-up**: nyala 06.00–11.59 → kirim briefing bila belum; 15.00–22.00 → kirim evaluasi bila belum; hari ini tanggal muda → kirim pengingat payday bila belum.
- **Anti-duplikat**: `notification_logs` unik per `(tanggal, jenis_pesan)`; restart tidak mengirim ulang.
- Server mati seharian → tidak ada pesan basi; tunggakan tampil di panel Dashboard Web App.

## Akses dari HP (LAN)

1. Backend sudah mem-bind `0.0.0.0:8000`.
2. Build frontend: `cd frontend && npm run build` → backend otomatis menyajikan PWA di `http://<IP-LAPTOP>:8000`.
3. Tambahkan Web App ke Home Screen HP untuk mode PWA (butuh HTTPS untuk install penuh; di LAN gunakan mode browser biasa).

## Catatan Keamanan

- `backend/.env` berisi token Fonnte & kunci enkripsi — jangan dibagikan/di-commit.
- Password vault dienkripsi AES-256-GCM; `VAULT_ENCRYPTION_KEY` harus tetap sama, jika berubah data lama tidak bisa didekripsi.
