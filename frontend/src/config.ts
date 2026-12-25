/**
 * Konfigurasi frontend.
 *
 * VITE_API_URL opsional:
 * - Kosong (default) -> base URL relatif. Cocok untuk development (Vite proxy
 *   `/api` -> backend) maupun production same-origin (nginx mem-proxy `/api`).
 * - Diisi (mis. http://192.168.18.28:8000) -> frontend memanggil backend langsung.
 */
const envBaseUrl = import.meta.env.VITE_API_URL?.trim() ?? "";

export const API_URL = envBaseUrl.replace(/\/+$/, "");

/** Prefix API resmi. Alias lama `/api` tetap aktif di backend untuk kompatibilitas. */
export const API_PREFIX = "/api/v1";
