import { useEffect, useRef, useState } from "react";
import { Download, FileSpreadsheet, FileUp, Plus, RefreshCw, Trash2, Upload } from "lucide-react";
import { api, apiErrorMessage } from "../lib/api";
import { downloadFromApi } from "../lib/download";
import { monthName, rupiah, todayISO } from "../lib/format";
import type { Category, FinanceSummary, Transaction } from "../lib/types";

const expenseTypeLabel: Record<Transaction["expense_type"], string> = {
  one_time: "Hanya bulan ini",
  fixed_recurring: "Rutin tiap bulan",
  installment: "Cicilan / tenor",
};

export default function FinancePage() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [summary, setSummary] = useState<FinanceSummary | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [title, setTitle] = useState("");
  const [amount, setAmount] = useState("");
  const [categoryId, setCategoryId] = useState<string>("");
  const [txDate, setTxDate] = useState(todayISO());
  const [expenseType, setExpenseType] = useState<Transaction["expense_type"]>("one_time");
  const [tenor, setTenor] = useState("6");
  const [busy, setBusy] = useState(false);
  const [ioMsg, setIoMsg] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [sumRes, txRes, catRes] = await Promise.all([
        api.get<FinanceSummary>("/api/finance/summary", { params: { year, month } }),
        api.get<Transaction[]>("/api/finance/transactions", { params: { year, month } }),
        api.get<Category[]>("/api/finance/categories"),
      ]);
      setSummary(sumRes.data);
      setTransactions(txRes.data);
      setCategories(catRes.data);
      if (!categoryId && catRes.data.length) {
        const expense = catRes.data.find((c) => c.category_type === "expense");
        setCategoryId(String(expense?.id ?? catRes.data[0].id));
      }
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [year, month]);

  async function addTransaction(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post("/api/finance/transactions", {
        title: title.trim(),
        amount: Number(amount),
        category_id: categoryId ? Number(categoryId) : null,
        transaction_date: txDate,
        expense_type: expenseType,
        tenor_total: expenseType === "installment" ? Number(tenor) : null,
      });
      setTitle("");
      setAmount("");
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function removeTx(id: number) {
    if (!confirm("Hapus transaksi ini?")) return;
    try {
      await api.delete(`/api/finance/transactions/${id}`);
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function exportFile(kind: "excel" | "csv") {
    setError("");
    setIoMsg("");
    try {
      const ext = kind === "excel" ? "xlsx" : "csv";
      await downloadFromApi(`/api/io/export/${kind}`, `rekap-${year}-${String(month).padStart(2, "0")}.${ext}`, {
        year,
        month,
      });
      setIoMsg(`Berhasil mengunduh rekap ${kind.toUpperCase()}.`);
    } catch (err) {
      setError(apiErrorMessage(err, "Gagal mengekspor."));
    }
  }

  async function importFile(file: File) {
    setError("");
    setIoMsg("");
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await api.post("/api/io/import/transactions", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const { imported, skipped, errors } = res.data;
      setIoMsg(`Import selesai: ${imported} baris masuk, ${skipped} dilewati.${errors?.length ? " " + errors[0] : ""}`);
      await load();
    } catch (err) {
      setError(apiErrorMessage(err, "Gagal mengimpor file."));
    } finally {
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  const years = [now.getFullYear() - 1, now.getFullYear(), now.getFullYear() + 1];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Keuangan Bulanan</h1>
          <p className="text-sm text-slate-400">Pemasukan, pengeluaran rutin/cicilan, tabungan & jatah harian.</p>
        </div>
        <div className="flex gap-2">
          <select className="input !w-auto" value={month} onChange={(e) => setMonth(Number(e.target.value))}>
            {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
              <option key={m} value={m}>
                {monthName(m)}
              </option>
            ))}
          </select>
          <select className="input !w-auto" value={year} onChange={(e) => setYear(Number(e.target.value))}>
            {years.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
          <button className="btn-ghost" onClick={load} disabled={loading}>
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          </button>
        </div>
      </div>

      {error && <p className="rounded-xl bg-rose-500/10 px-4 py-2 text-sm text-rose-300">{error}</p>}
      {ioMsg && <p className="rounded-xl bg-emerald-500/10 px-4 py-2 text-sm text-emerald-300">{ioMsg}</p>}

      <div className="card flex flex-wrap items-center gap-2">
        <span className="mr-1 inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-wide text-slate-400">
          <FileSpreadsheet size={14} /> Excel
        </span>
        <button
          className="btn-ghost !px-3 !py-1.5 text-xs"
          onClick={() => downloadFromApi("/api/io/template/transactions", "template-transaksi.xlsx")}
        >
          <Download size={14} /> Template
        </button>
        <button className="btn-ghost !px-3 !py-1.5 text-xs" onClick={() => fileRef.current?.click()}>
          <FileUp size={14} /> Import Excel
        </button>
        <button className="btn-ghost !px-3 !py-1.5 text-xs" onClick={() => exportFile("excel")}>
          <Upload size={14} /> Export Excel
        </button>
        <button className="btn-ghost !px-3 !py-1.5 text-xs" onClick={() => exportFile("csv")}>
          <Upload size={14} /> Export CSV
        </button>
        <input
          ref={fileRef}
          type="file"
          accept=".xlsx,.xlsm"
          className="hidden"
          onChange={(e) => e.target.files?.[0] && importFile(e.target.files[0])}
        />
        <span className="ml-auto text-xs text-slate-500">Impor data anggaran lama tanpa input ulang.</span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="card">
          <p className="text-xs text-slate-400">Pemasukan</p>
          <p className="mt-1 text-xl font-bold text-emerald-400">{rupiah(summary?.total_income ?? 0)}</p>
        </div>
        <div className="card">
          <p className="text-xs text-slate-400">Pengeluaran</p>
          <p className="mt-1 text-xl font-bold text-rose-400">{rupiah(summary?.total_expense ?? 0)}</p>
        </div>
        <div className="card">
          <p className="text-xs text-slate-400">Tabungan</p>
          <p className="mt-1 text-xl font-bold text-sky-400">{rupiah(summary?.total_savings ?? 0)}</p>
        </div>
        <div className="card">
          <p className="text-xs text-slate-400">Sisa Uang</p>
          <p className="mt-1 text-xl font-bold">{rupiah(summary?.remaining_money ?? 0)}</p>
          <p className="mt-1 text-xs text-slate-400">
            Harian ± {rupiah(summary?.daily_allowance ?? 0)} · Mingguan ± {rupiah(summary?.weekly_allowance ?? 0)}
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <section className="card">
          <h2 className="mb-3 text-sm font-bold uppercase tracking-wide text-slate-300">Catat Transaksi</h2>
          <form onSubmit={addTransaction} className="space-y-3">
            <div>
              <label className="label">Nama transaksi</label>
              <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="Contoh: Gaji / Bayar kos / Cicilan pinjol" />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="label">Nominal (Rp)</label>
                <input type="number" min={1} className="input" value={amount} onChange={(e) => setAmount(e.target.value)} required />
              </div>
              <div>
                <label className="label">Pos / kategori</label>
                <select className="input" value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.category_type})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label">Tanggal</label>
                <input type="date" className="input" value={txDate} onChange={(e) => setTxDate(e.target.value)} required />
              </div>
              <div>
                <label className="label">Sifat pengeluaran</label>
                <select
                  className="input"
                  value={expenseType}
                  onChange={(e) => setExpenseType(e.target.value as Transaction["expense_type"])}
                >
                  <option value="one_time">Hanya bulan ini</option>
                  <option value="fixed_recurring">Rutin tiap bulan</option>
                  <option value="installment">Cicilan / tenor</option>
                </select>
              </div>
              {expenseType === "installment" && (
                <div>
                  <label className="label">Jumlah bulan tenor</label>
                  <input type="number" min={1} className="input" value={tenor} onChange={(e) => setTenor(e.target.value)} />
                </div>
              )}
            </div>
            <button className="btn-primary" disabled={busy}>
              <Plus size={16} /> Simpan transaksi
            </button>
          </form>

          <div className="mt-5 border-t border-slate-800 pt-4">
            <h3 className="mb-2 text-xs font-bold uppercase tracking-wide text-slate-400">Total per pos</h3>
            <div className="space-y-1">
              {(summary?.per_category ?? []).map((c) => (
                <div key={c.name} className="flex items-center justify-between text-sm">
                  <span className="text-slate-300">
                    {c.name}{" "}
                    <span className="text-xs text-slate-500">
                      ({c.type === "income" ? "masuk" : c.type === "savings" ? "tabungan" : "keluar"})
                    </span>
                  </span>
                  <span className={c.type === "expense" ? "text-rose-300" : "text-emerald-300"}>{rupiah(c.total)}</span>
                </div>
              ))}
              {!summary?.per_category?.length && <p className="text-sm text-slate-500">Belum ada transaksi bulan ini.</p>}
            </div>
          </div>
        </section>

        <section className="card">
          <h2 className="mb-3 text-sm font-bold uppercase tracking-wide text-slate-300">
            Transaksi {monthName(month)} {year}
          </h2>
          <div className="space-y-2">
            {loading && <p className="text-sm text-slate-500">Memuat...</p>}
            {!loading && transactions.length === 0 && <p className="text-sm text-slate-500">Belum ada transaksi.</p>}
            {transactions.map((t) => (
              <div key={t.id} className="flex items-start justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/40 p-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold">{t.title}</p>
                  <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-400">
                    <span className="rounded bg-slate-800 px-1.5 py-0.5">{t.category_name ?? "Tanpa pos"}</span>
                    <span>{expenseTypeLabel[t.expense_type]}</span>
                    {t.expense_type === "installment" && t.tenor_total && (
                      <span>
                        sisa {Math.max(t.tenor_total - (t.tenor_current ?? 1), 0)} / {t.tenor_total} bulan
                      </span>
                    )}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`whitespace-nowrap text-sm font-bold ${t.category_type === "income" ? "text-emerald-400" : "text-rose-300"}`}>
                    {rupiah(t.amount)}
                  </span>
                  <button className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-800 hover:text-rose-400" onClick={() => removeTx(t.id)}>
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
