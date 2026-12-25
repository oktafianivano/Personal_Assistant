import axios from "axios";

import { API_PREFIX, API_URL } from "../config";

/**
 * Client HTTP terpusat.
 * Semua endpoint resmi memakai prefix /api/v1; token disimpan di localStorage.
 */
export const api = axios.create({
  baseURL: `${API_URL}${API_PREFIX}`,
  headers: { "Content-Type": "application/json" },
});

const TOKEN_KEY = "wpa_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (error) => {
    if (error?.response?.status === 401) {
      setToken(null);
      if (!window.location.pathname.startsWith("/login")) {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export function apiErrorMessage(error: unknown, fallback = "Terjadi kesalahan."): string {
  const anyErr = error as any;
  const detail = anyErr?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
  if (anyErr?.message) return anyErr.message;
  return fallback;
}
