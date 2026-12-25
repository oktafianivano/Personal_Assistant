# Web Personal Assistant — Frontend

UI React + Vite (TypeScript) untuk Web Personal Assistant. Semua panggilan API
terpusat lewat `src/services/api.ts` dengan prefix resmi `/api/v1`.

## Menjalankan (development)

```bash
npm install
npm run dev
```

Vite berjalan di `http://localhost:5173` dan mem-proxy `/api` ke backend
`http://127.0.0.1:8000`. Bila backend di alamat lain, isi `VITE_API_URL` di
`frontend/.env` (lihat `.env.example`).

## Perintah lain

```bash
npm run build     # type-check (tsc -b) + build produksi ke dist/
npm run preview   # pratinjau hasil build
npm run lint      # oxlint
npm test          # unit test util (tsx --test)
```

## Struktur

```
src/
├── components/   # Layout, ScheduleCard, dsb.
├── pages/        # Login, Dashboard, Schedules, Finance, Wishlist, Vault, Notifications
├── services/     # api.ts (axios /api/v1) & auth.tsx (AuthProvider)
├── types/        # Tipe TypeScript bersama
├── utils/        # format.ts (rupiah, tanggal) & download.ts
├── config.ts     # API_URL (VITE_API_URL) & API_PREFIX
├── App.tsx       # Routing
└── main.tsx      # Entry point React
tests/            # Unit test util (node:test via tsx)
```

Dokumentasi lengkap (instalasi, env, Docker, jadwal pengingat, troubleshooting)
ada di [README utama](../README.md).
