# Web Personal Assistant 🧰

Web Personal Assistant adalah aplikasi web (PWA) *local-first* untuk mengelola jadwal & tugas, keuangan pribadi, wishlist, dan vault akun berpassword terenkripsi — dilengkapi pengingat otomatis via WhatsApp (Fonnte) dan impor/ekspor Excel.

## ✨ Fitur Utama

- **Autentikasi (token HMAC)**: Registrasi, login, dan profil pengguna. Password di-hash dengan PBKDF2-SHA256; token login berlaku 7 hari (bisa diatur lewat `TOKEN_TTL_DAYS`).
- **Dashboard**: Ringkasan jadwal hari ini, tugas belum selesai, dan kondisi keuangan bulan berjalan.
- **Jadwal & Tugas**: Catat acara (*event*) dan tugas (*task*) dengan tanggal & jam, tandai selesai/lewati, atau *reschedule* (jumlah reschedule tercatat).
- **Keuangan & Tabungan**:
  - Kategori bawaan: Pemasukan, Pengeluaran, Belanja Bulanan, Skincare, PKT, Tabungan.
  - Transaksi sekali pakai (*one-time*), rutin bulanan (*fixed recurring*), dan cicilan ber-*tenor* (*installment*).
  - Ringkasan bulanan: total pemasukan, pengeluaran, tabungan, sisa uang, jatah harian & mingguan, serta rincian per kategori.
- **Wishlist**: Daftar barang impian dengan estimasi harga, prioritas, dan status (*pending* / *purchased* / *cancelled*).
- **Vault Akun**: Simpan akun & password (terenkripsi **AES-256-GCM**), satu akun bisa punya beberapa identifier (no HP + email), pencarian lintas identifier, edit, dan hapus.
- **Impor / Ekspor Excel**:
  - Unduh template transaksi & vault.
  - Impor transaksi dari `.xlsx` (validasi nominal, tanggal, dan sifat transaksi; baris bermasalah dilaporkan).
  - Pratinjau (*dry-run*) impor vault dengan password tersamarkan sebelum disimpan.
  - Impor vault mode *header* maupun *positional* (termasuk multi-identifier & baris lanjutan).
  - Ekspor rekap bulanan ke Excel (sheet **Transaksi** + **Ringkasan**) atau CSV.
- **Pengingat WhatsApp Otomatis**: *Daily Briefing* (07.00), *Evaluasi Sore* (17.00), dan pengingat tanggal muda (default tanggal 1 jam 08.00) lewat APScheduler + Fonnte, dengan *startup catch-up* dan anti-duplikat.
- **Notifikasi & Log**: Panel untuk mengirim pesan uji, memicu job secara manual, dan melihat riwayat pengiriman.
- **PWA**: Bisa ditambahkan ke Home Screen (install penuh butuh HTTPS; di LAN tetap bisa dibuka lewat browser).

## 🛠️ Teknologi yang Digunakan

**Frontend:**
- [React](https://reactjs.org/) 19 + [Vite](https://vitejs.dev/) 8
- [TypeScript](https://www.typescriptlang.org/)
- [Tailwind CSS](https://tailwindcss.com/)
- [Axios](https://axios-http.com/), [React Router](https://reactrouter.com/), [lucide-react](https://lucide.dev/), `vite-plugin-pwa`

**Backend:**
- [FastAPI](https://fastapi.tiangolo.com/) (Python 3.11)
- [SQLAlchemy](https://www.sqlalchemy.org/) (ORM)
- [APScheduler](https://apscheduler.readthedocs.io/) (Background Scheduler)
- [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) (konfigurasi `.env`)
- `cryptography` (AES-256-GCM untuk vault), `openpyxl` & `pandas` (Excel)

**Database:**
- [Supabase](https://supabase.com/) (PostgreSQL)

**Infrastruktur:**
- Docker (`backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`)
- GitHub Actions CI (`.github/workflows/ci.yml`)

---

## 🚀 Panduan Instalasi & Menjalankan Aplikasi

Pastikan kamu sudah menginstal **Python 3.11+**, **Node.js 20+**, dan memiliki akun **Supabase**. Backend dan frontend dijalankan di **dua terminal terpisah**.

### 1. Kloning Repositori
```bash
git clone https://github.com/oktafianivano/Personal_Assistant.git
cd Personal_Assistant
```

### 2. Setup Database (Supabase)
1. Buat proyek baru di [Supabase](https://supabase.com/).
2. Masuk ke menu **Project Settings → Database** dan salin **Connection string (URI)**.
3. Jika koneksi *direct* `db.<ref>.supabase.co` gagal (ISP IPv4-only), pakai **Session Pooler**:
   `postgresql://postgres.<ref>:PASSWORD@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres`
4. Tabel database dibuat otomatis saat backend pertama kali dijalankan (`Base.metadata.create_all`, aman bila tabel sudah ada).

### 3. Setup Backend (Terminal 1)
Buka terminal baru dan masuk ke folder `backend`:
```bash
cd backend
```

Buat dan aktifkan *virtual environment*:
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Mac/Linux
python3 -m venv .venv
source .venv/bin/activate
```

Instal dependensi:
```bash
pip install -r requirements.txt
```

Salin template environment menjadi `backend/.env`:
```bash
# Windows
copy .env.example .env
# Mac/Linux
cp .env.example .env
```

Isi `backend/.env` minimal seperti berikut (daftar lengkap ada di tabel bawah):
```env
APP_ENV=development
DATABASE_URL=postgresql://postgres:PASSWORD@db.PROJECT_REF.supabase.co:5432/postgres
APP_SECRET_KEY=ganti-dengan-kunci-acak-panjang-minimal-32-karakter
VAULT_ENCRYPTION_KEY=ganti-dengan-kunci-vault-acak-minimal-32-karakter
FONNTE_API_TOKEN=token_dari_fonnte
FONNTE_TARGET_PHONE=628xxxxxxxxxx
```

Jalankan server backend:
```bash
python main.py
```

Atau bila ingin auto-reload saat ngoding:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Saat berjalan, terminal menampilkan banner dengan tautan berikut:
- **Web App** (bila frontend sudah di-*build* ke `frontend/dist`): http://127.0.0.1:8000
- **API v1**: http://127.0.0.1:8000/api/v1
- **Swagger / Docs**: http://127.0.0.1:8000/docs
- **Health check**: http://127.0.0.1:8000/health

> `0.0.0.0:8000` di log uvicorn adalah alamat *bind* — jangan dibuka di browser. Gunakan `http://127.0.0.1:8000` / `http://localhost:8000`, atau `http://<IP-KOMPUTER>:8000` dari perangkat lain di jaringan yang sama.

#### Variabel Environment Backend (`backend/.env`)

| Variabel | Default | Keterangan |
| --- | --- | --- |
| `APP_ENV` | `development` | `development` \| `testing` \| `production` |
| `TIMEZONE` | `Asia/Jakarta` | Zona waktu scheduler & health check |
| `DATABASE_URL` | `postgresql://postgres:postgres@localhost:5432/postgres` | Connection string Supabase PostgreSQL (SQLite didukung untuk test) |
| `APP_SECRET_KEY` | `change-me` | Kunci HMAC untuk tanda tangan token login — **wajib diganti** |
| `VAULT_ENCRYPTION_KEY` | `default-insecure-key-change-me-32b` | Kunci AES-256-GCM untuk password vault (min. 32 karakter) — **wajib diganti & jangan diubah setelah ada data** |
| `TOKEN_TTL_DAYS` | `7` | Masa berlaku token login (hari) |
| `FONNTE_API_TOKEN` | *(kosong)* | Token API [Fonnte](https://fonnte.com/) |
| `FONNTE_TARGET_PHONE` | *(kosong)* | Nomor tujuan pengingat, format `628xxxxxxxxxx` |
| `FONNTE_API_URL` | `https://api.fonnte.com/send` | Endpoint kirim Fonnte |
| `PAYDAY_DAY` | `1` | Tanggal pengingat tanggal muda (1–28) |
| `PAYDAY_HOUR` | `8` | Jam kirim pengingat tanggal muda (0–23) |
| `CORS_ORIGINS` | `*` | Daftar origin dipisahkan koma, mis. `http://localhost:5173,http://192.168.1.10:5173` |

> Perubahan `.env` dibaca saat backend *start* — **restart backend** setelah mengubahnya.

### 4. Setup Frontend (Terminal 2)
Buka terminal **baru** (biarkan terminal backend tetap berjalan) dan masuk ke folder `frontend`:
```bash
cd frontend
```

Instal dependensi Node.js:
```bash
npm install
```

Jalankan server pengembangan:
```bash
npm run dev
```

Buka tautan yang tercetak di terminal: **http://localhost:5173** → daftar akun pertama → login.

- Vite berjalan di port `5173` dan mem-proxy `/api` ke `http://127.0.0.1:8000`, jadi frontend memanggil `/api/v1/...` di origin yang sama.
- Opsional, buat `frontend/.env` bila backend berada di alamat lain:
  ```env
  VITE_API_URL=http://192.168.18.28:8000
  ```
  Jika dikosongkan, frontend memakai origin yang sama (Vite proxy saat development, nginx proxy saat Docker).
- Perintah lain: `npm run lint` (oxlint), `npm test` (unit test util), `npm run build` (type-check + build ke `dist/`), `npm run preview`.

### 5. Sekali Klik (Windows)
Jalankan `start-assistant.bat` — script membuka dua jendela CMD (backend `.venv` + frontend), menunggu beberapa detik, lalu membuka http://localhost:5173 di browser.

### 6. Versi API
Semua endpoint resmi berada di prefix **`/api/v1`** (terlihat di Swagger). Prefix lama **`/api/...`** tetap aktif sebagai alias kompatibilitas, tetapi tidak ditampilkan di dokumentasi.

- Info API: `GET /api`
- Health: `GET /health`
- Docs: `GET /docs`, OpenAPI: `GET /openapi.json`

### 7. Daftar Endpoint Utama

| Modul | Endpoint (`/api/v1`) |
| --- | --- |
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` (header `Authorization: Bearer <token>`) |
| Jadwal/Tugas | `GET /schedules/` (`?target_date=&status=`), `POST /schedules/`, `PATCH /schedules/{id}/status`, `POST /schedules/{id}/reschedule` |
| Keuangan | `GET /finance/categories`, `POST /finance/categories`, `POST /finance/seed-categories` |
| Transaksi | `GET /finance/transactions` (`?year=&month=&expense_type=`), `POST /finance/transactions`, `DELETE /finance/transactions/{id}` |
| Ringkasan | `GET /finance/summary?year=&month=` |
| Wishlist | `GET /finance/wishlist` (`?status_filter=`), `POST /finance/wishlist`, `PATCH /finance/wishlist/{id}/status`, `DELETE /finance/wishlist/{id}` |
| Vault | `GET /vault/` (`?search=`), `POST /vault/`, `PATCH /vault/{id}`, `DELETE /vault/{id}`, `DELETE /vault/all?confirm=HAPUS` |
| Excel | `GET /io/template/transactions`, `GET /io/template/vault`, `POST /io/import/transactions`, `POST /io/preview/vault`, `POST /io/import/vault`, `GET /io/export/excel?year=&month=`, `GET /io/export/csv?year=&month=` |
| Notifikasi | `GET /notifications/logs?limit=30`, `POST /notifications/test`, `POST /notifications/send/morning-briefing`, `POST /notifications/send/evening-evaluation`, `POST /notifications/send/payday`, `POST /notifications/catch-up` |
| Sistem | `GET /system/health`, `GET /system/config` |

> Status `GET /system/health`: `status` (`ok`/`degraded`), `database_connected`, `scheduler_running`, `jobs`, `timezone`, `now`, `payday`.

### 8. Logika Scheduler & Cara Mengubah Jadwal Pengingat
Scheduler berjalan di background memakai zona waktu `TIMEZONE` (default `Asia/Jakarta`):
- **07.00 — Daily Briefing**: daftar acara hari ini + daftar tugas & statusnya.
- **17.00 — Evaluasi & Input Sore**: tugas berstatus `pending`/`rescheduled` hingga hari ini.
- **Tanggal muda (`PAYDAY_DAY`) pukul `PAYDAY_HOUR` — Pengingat Gajian**: pengingat mencatat pemasukan, alokasi tabungan, dan cek cicilan.
- **Startup catch-up**: bila backend baru dinyalakan — pukul 06.00–11.59 kirim briefing pagi yang belum terkirim; pukul 15.00–22.00 kirim evaluasi sore yang belum; jika hari ini tanggal `PAYDAY_DAY` dan jam 06–22 kirim pengingat tanggal muda yang belum.
- **Anti-duplikat**: tabel `notification_logs` unik per `(notification_date, message_type)`; job yang sudah berstatus `sent` tidak dikirim ulang meskipun backend di-restart.

Cara mengubah jadwal:
- **Pengingat tanggal muda**: ubah `PAYDAY_DAY` / `PAYDAY_HOUR` di `backend/.env`, lalu restart backend.
- **Jam Daily Briefing (07.00) & Evaluasi Sore (17.00)**: ubah `hour` pada `scheduler.add_job(...)` di fungsi `init_scheduler()` di `backend/app/scheduler.py`, lalu restart backend.
- **Rentang catch-up**: ubah kondisi jam di fungsi `check_startup_catchup()` pada file yang sama.
- **Zona waktu**: ubah `TIMEZONE` di `backend/.env`.

### 9. Impor / Ekspor Excel
- **Template**: tombol unduh di halaman Keuangan (template transaksi) dan Vault (template akun) atau langsung ke endpoint `/api/v1/io/template/...`.
- **Impor transaksi**: file `.xlsx` dengan sheet `Transaksi` (atau sheet aktif) dan header wajib **Judul Transaksi** & **Nominal**. Kolom didukung: Nama Pos/Kategori, Tanggal (`YYYY-MM-DD` atau `DD/MM/YYYY`), Sifat (`Hanya bulan ini` / `Rutin tiap bulan` / `Cicilan`), Tenor (wajib bila Cicilan), Tipe Pos (`pemasukan` / `pengeluaran` / `tabungan`). Pos baru dibuat otomatis; baris tidak valid dilewati dan dilaporkan di `errors`.
- **Pratinjau vault**: unggah `.xlsx` ke `/io/preview/vault` untuk melihat hasil bacaan (password disamarkan `•`) sebelum disimpan.
- **Impor vault**: header dikenali otomatis (Kategori Akun, Nama Akun, Email/Username/No HP, Password/PIN, Catatan) atau mode *positional* (kolom 1–5). Mendukung beberapa identifier untuk satu akun dan baris lanjutan (kategori/nama sama digabung). Password disimpan terenkripsi.
- **Ekspor**: `/io/export/excel` (sheet **Transaksi** + **Ringkasan**) dan `/io/export/csv` (delimiter `;`, dengan BOM agar rapi di Excel).

### 10. Troubleshooting WhatsApp (Fonnte)
Jika pengingat tidak terkirim atau log pengiriman berstatus `failed`:
1. **Cek kredensial**: pastikan `FONNTE_API_TOKEN` dan `FONNTE_TARGET_PHONE` (format `628xxxxxxxxxx`) sudah benar di `backend/.env`, lalu restart backend. Tanpa kredensial, pengiriman mengembalikan `Fonnte credentials not configured` dan log tercatat `failed`.
2. **Cek koneksi perangkat**: pastikan status perangkat di dasbor Fonnte **Connected**.
3. **Re-scan QR**: bila koneksi bermasalah, lakukan *Disconnect* lalu *scan* ulang QR code.
4. **Resend pesan**: klik *Resend* pada log pengiriman di dasbor Fonnte untuk mengirim ulang pesan yang tertunda.
5. **Pastikan HP aktif**: perangkat yang dipakai *scan* QR terhubung ke internet dan aplikasi WhatsApp tidak dalam mode tidur.
6. **Uji dari aplikasi**: halaman **Notifikasi WA** → *Kirim Pesan Uji*, atau `POST /api/v1/notifications/test` dengan body `{"message": "..."}`. Cek riwayat di `GET /api/v1/notifications/logs`.
7. **Anti-duplikat**: bila hari ini sudah tercatat `sent`, job manual tidak mengirim ulang (kecuali status masih `failed`/belum ada).

### 11. Akses dari HP (LAN)
1. Backend sudah mem-*bind* `0.0.0.0:8000`, dan Vite dev server memakai `host: true` di port `5173`.
2. Di HP (jaringan Wi-Fi yang sama), buka `http://<IP-KOMPUTER>:5173` (pastikan firewall Windows mengizinkan Node.js). Cari IP dengan `ipconfig` (IPv4 Address).
3. Alternatif tanpa Vite: jalankan `npm run build` di `frontend`, lalu backend otomatis menyajikan hasil build (SPA) di `http://<IP-KOMPUTER>:8000`.
4. Mode PWA *install* penuh butuh HTTPS; di LAN via HTTP gunakan browser biasa.

### 12. Test & CI
**Backend (pytest)** — memakai database SQLite sementara di folder temp, tidak menyentuh Supabase:
```bash
cd backend
pip install -r requirements-dev.txt
pytest
```
Cakupan: health & config, auth (register/login/token), jadwal, keuangan & wishlist, vault (enkripsi/multi-identifier), impor/ekspor Excel, dan alias `/api`.

**Frontend (Node test runner via tsx):**
```bash
cd frontend
npm test
npm run lint
npm run build
```

Setiap `push`/`pull request` ke branch `main` otomatis menjalankan test backend & frontend melalui GitHub Actions (`.github/workflows/ci.yml`).

### 13. Menjalankan dengan Docker Compose (Opsional)
Prasyarat: Docker Desktop, `backend/.env` sudah terisi. Opsional salin `.env.example` di root menjadi `.env`:
```bash
docker compose up -d --build
```
- Frontend (nginx): http://localhost:3000 — nginx mem-proxy `/api` dan `/health` ke service `backend`, jadi frontend memakai origin yang sama.
- Backend: http://localhost:8000 — docs di http://localhost:8000/docs.
- Hentikan: `docker compose down`.

Catatan:
- Image backend hanya memuat `app/`, `main.py`, dan `requirements.txt` (tanpa tests/scripts/.env); kredensial diberikan lewat `env_file: ./backend/.env`.
- `APP_ENV` default Compose `development`; ubah lewat root `.env` (mis. `APP_ENV=production`).
- Bila browser harus memanggil backend di alamat lain, isi `VITE_API_URL` di root `.env` saat build.

### 14. Struktur Project

```
Personal_Assistant/
├── .github/
│   └── workflows/
│       └── ci.yml             # CI: pytest backend + lint/test/build frontend
├── backend/                   # API FastAPI (Python)
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies.py  # Dependency injection (require_auth)
│   │   │   ├── router.py        # Registrasi versi API (/api/v1 + alias /api)
│   │   │   └── endpoints/       # auth, schedules, finance, vault, notifications, system, io_excel
│   │   ├── crud/              # Operasi database per domain (user, schedule, finance, vault, notification)
│   │   ├── services/          # crypto (AES-256-GCM) & fonnte (WhatsApp gateway)
│   │   ├── auth.py            # Hashing password & token HMAC bertanda tangan
│   │   ├── config.py          # Konfigurasi environment (pydantic-settings)
│   │   ├── database.py        # Engine, SessionLocal, Base, get_db
│   │   ├── models.py          # Model SQLAlchemy (tabel database)
│   │   ├── scheduler.py       # APScheduler: briefing, evaluasi, payday, catch-up
│   │   ├── schemas.py         # Skema Pydantic (validasi request API)
│   │   └── utils.py           # Helper: aturan bulan transaksi, serializer, kategori default
│   ├── scripts/               # Helper manual (cek parse & impor ulang vault dari Excel)
│   ├── tests/                 # Unit/integration test backend (pytest + SQLite temp)
│   ├── .env                   # Environment rahasia (TIDAK di-commit)
│   ├── .env.example           # Template konfigurasi environment
│   ├── .dockerignore
│   ├── .gitignore
│   ├── Dockerfile             # Image backend (uvicorn)
│   ├── main.py                # Entry point FastAPI + banner URL
│   ├── pytest.ini             # Konfigurasi pytest
│   ├── requirements.txt       # Dependensi Python (produksi)
│   └── requirements-dev.txt   # Dependensi tambahan (pytest, httpx)
├── frontend/                  # UI React + Vite + TypeScript
│   ├── public/                # Aset statis (ikon, favicon)
│   ├── src/
│   │   ├── components/        # Layout, ScheduleCard
│   │   ├── pages/             # Login, Dashboard, Schedules, Finance, Wishlist, Vault, Notifications
│   │   ├── services/          # api.ts (axios /api/v1) & auth.tsx (AuthProvider)
│   │   ├── types/             # Definisi tipe TypeScript
│   │   ├── utils/             # format.ts (rupiah, tanggal) & download.ts
│   │   ├── App.tsx            # Routing & guard autentikasi
│   │   ├── config.ts          # API_URL (VITE_API_URL) & API_PREFIX
│   │   └── main.tsx           # Entry point React
│   ├── tests/                 # Unit test util (node:test via tsx)
│   ├── Dockerfile             # Build statis + nginx
│   ├── nginx.conf.template    # Proxy /api → backend, cache aset, SPA fallback
│   ├── .env.example           # Template VITE_API_URL
│   ├── .dockerignore
│   ├── .gitignore
│   ├── package.json           # Dependensi & script Node.js
│   └── vite.config.ts         # Vite + proxy /api + PWA
├── .env.example               # Contoh konfigurasi Docker Compose
├── docker-compose.yml         # Orkestrasi backend + frontend
├── start-assistant.bat        # Launcher sekali klik (Windows)
├── LICENSE                    # Lisensi MIT
└── README.md                  # Dokumentasi
```

### 15. Catatan Keamanan
- `backend/.env` berisi `DATABASE_URL`, token Fonnte, `APP_SECRET_KEY`, dan `VAULT_ENCRYPTION_KEY` — **jangan dibagikan / di-commit**. Repo ini publik; `.gitignore` sudah mengecualikan `.env`, `.venv`, `node_modules`, `dist`, file Excel/CSV pribadi, dan `vaultaccount.*`.
- Password vault dienkripsi **AES-256-GCM**; `VAULT_ENCRYPTION_KEY` harus tetap sama. Jika berubah, data lama tidak bisa didekripsi. Password database user di-hash PBKDF2-SHA256 (100.000 iterasi).
- Token login disimpan di `localStorage` browser dan dikirim sebagai header `Authorization: Bearer`. Tidak ada refresh token: setelah `TOKEN_TTL_DAYS` (default 7 hari) atau logout, pengguna perlu login ulang.
- Default `CORS_ORIGINS=*` memudahkan akses LAN/development. Untuk produksi, batasi ke origin frontend dan gunakan HTTPS.
- Proyek ini belum memiliki rate limiting, OTP, audit log admin, atau migrasi Alembic — pembuatan tabel memakai `create_all` saat startup.
- `backend/scripts/import_vault_real.py` **menghapus seluruh isi vault** sebelum impor ulang dari `vaultaccount.xlsx`; jalankan hanya jika kamu paham risikonya.

## 📝 Lisensi
Proyek ini dilisensikan di bawah **MIT License** — lihat file [LICENSE](LICENSE).
