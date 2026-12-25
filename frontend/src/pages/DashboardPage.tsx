import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Plus, RefreshCw, TrendingDown, TrendingUp, Wallet, PiggyBank } from "lucide-react";
import { api, apiErrorMessage } from "../lib/api";
import { monthName, rupiah, todayISO } from "../lib/format";
import type { FinanceSummary, ScheduleItem } from "../lib/types";
import ScheduleCard from "../components/ScheduleCard";

export default function DashboardPage() {
  const today = todayISO();
  const now = new Date();
  const [todayItems, setTodayItems] = useState<ScheduleItem[]>([]);
  const [overdueItems, setOverdueItems] = useState<ScheduleItem[]>([]);
  const [summary, setSummary] = useState<FinanceSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [title, setTitle] = useState("");
  const [itemType, setItemType] = useState<"task" | "event">("task");
  const [time, setTime] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    try {
      const [todayRes, pendingRes, summaryRes] = await Promise.all([
        api.get<ScheduleItem[]>("/api/schedules/", { params: { target_date: today } }),
        api.get<ScheduleItem[]>("/api/schedules/", { params: { status: "pending" } }),
        api.get<FinanceSummary>("/api/finance/summary", {
          params: { year: now.getFullYear(), month: now.getMonth() + 1 },
        }),
      ]);
      setTodayItems(todayRes.data);
      setOverdueItems(
        pendingRes.data.filter((i) => i.scheduled_date < today)
      );
      setSummary(summaryRes.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function addItem(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    setBusy(true);
    setError("");
    try {
      await api.post("/api/schedules/", {
        title: title.trim(),
        item_type: itemType,
        scheduled_date: today,
        scheduled_time: time || null,
      });
      setTitle("");
      setTime("");
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Dashboard</h1>
          <p className="text-sm text-slate-400">
            {new Date().toLocaleDateString("id-ID", { weekday: "long", day: "numeric", month: "long", year: "numeric" })}
          </p>
        </div>
        <button className="btn-ghost" onClick={load} disabled={loading}>
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} /> Muat ulang
        </button>
      </div>

      {error && <p className="rounded-xl bg-rose-500/10 px-4 py-2 text-sm text-rose-300">{error}</p>}

      {/* Finance snapshot */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="card">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <TrendingUp size={14} /> Pemasukan {summary ? monthName(summary.month) : ""}
          </div>
          <p className="mt-2 text-xl font-bold text-emerald-400">{rupiah(summary?.total_income ?? 0)}</p>
        </div>
        <div className="card">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <TrendingDown size={14} /> Pengeluaran
          </div>
          <p className="mt-2 text-xl font-bold text-rose-400">{rupiah(summary?.total_expense ?? 0)}</p>
        </div>
        <div className="card">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <PiggyBank size={14} /> Tabungan
          </div>
          <p className="mt-2 text-xl font-bold text-sky-400">{rupiah(summary?.total_savings ?? 0)}</p>
        </div>
        <div className="card">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Wallet size={14} /> Sisa Uang
          </div>
          <p className="mt-2 text-xl font-bold">{rupiah(summary?.remaining_money ?? 0)}</p>
          <p className="mt-1 text-xs text-slate-400">
            Jatah harian ± {rupiah(summary?.daily_allowance ?? 0)}
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Today */}
        <section className="card">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wide text-slate-300">Agenda Hari Ini</h2>
            <Link to="/schedules" className="inline-flex items-center gap-1 text-xs text-brand-300 hover:text-brand-200">
              Semua jadwal <ArrowRight size={12} />
            </Link>
          </div>

          <form onSubmit={addItem} className="mb-4 space-y-2 rounded-xl border border-slate-800 bg-slate-950/40 p-3">
            <input
              className="input"
              placeholder="Tambah tugas/acara hari ini..."
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
            <div className="flex flex-wrap gap-2">
              <select className="input !w-auto" value={itemType} onChange={(e) => setItemType(e.target.value as "task" | "event")}>
                <option value="task">Tugas</option>
                <option value="event">Acara</option>
              </select>
              <input type="time" className="input !w-auto" value={time} onChange={(e) => setTime(e.target.value)} />
              <button className="btn-primary !px-3" disabled={busy || !title.trim()}>
                <Plus size={16} /> Tambah
              </button>
            </div>
          </form>

          <div className="space-y-2">
            {todayItems.length === 0 && !loading && (
              <p className="py-6 text-center text-sm text-slate-500">Belum ada agenda untuk hari ini.</p>
            )}
            {todayItems.map((item) => (
              <ScheduleCard key={item.id} item={item} onChanged={load} />
            ))}
          </div>
        </section>

        {/* Overdue */}
        <section className="card">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wide text-slate-300">Belum Terlaksana / Perlu Ditindaklanjuti</h2>
            <span className="rounded-full bg-rose-500/15 px-2 py-0.5 text-xs font-semibold text-rose-300">
              {overdueItems.length}
            </span>
          </div>
          <p className="mb-3 text-xs text-slate-500">
            Item dari hari sebelumnya yang masih pending. Tandai selesai, geser, atau batalkan.
          </p>
          <div className="space-y-2">
            {overdueItems.length === 0 && !loading && (
              <p className="py-6 text-center text-sm text-slate-500">Tidak ada tunggakan. Mantap! 🎉</p>
            )}
            {overdueItems.map((item) => (
              <ScheduleCard key={item.id} item={item} onChanged={load} overdue />
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
