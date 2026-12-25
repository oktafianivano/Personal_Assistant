import assert from "node:assert/strict";
import test from "node:test";

import { formatDate, monthName, rupiah, todayISO } from "../src/utils/format";

const normalizeSpaces = (value: string) => value.replace(/[\s\u00a0]+/g, " ").trim();

test("rupiah memformat angka ke Rupiah tanpa desimal", () => {
  assert.equal(normalizeSpaces(rupiah(15000)), "Rp 15.000");
  assert.equal(normalizeSpaces(rupiah(1250000)), "Rp 1.250.000");
});

test("rupiah menangani nilai tidak valid sebagai 0", () => {
  assert.equal(normalizeSpaces(rupiah(Number.NaN)), "Rp 0");
  assert.equal(normalizeSpaces(rupiah(Number.POSITIVE_INFINITY)), "Rp 0");
});

test("monthName mengembalikan nama bulan Indonesia", () => {
  assert.equal(monthName(1), "Januari");
  assert.equal(monthName(8), "Agustus");
  assert.equal(monthName(12), "Desember");
});

test("todayISO menghasilkan tanggal lokal berformat YYYY-MM-DD", () => {
  const iso = todayISO();
  assert.match(iso, /^\d{4}-\d{2}-\d{2}$/);

  const now = new Date();
  const expected = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0"),
  ].join("-");
  assert.equal(iso, expected);
});

test("formatDate memformat tanggal tanpa bergeser zona waktu", () => {
  const expected = new Date("2026-01-01T00:00:00").toLocaleDateString("id-ID", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
  assert.equal(formatDate("2026-01-01"), expected);
  assert.match(formatDate("2026-01-01"), /2026/);
});
