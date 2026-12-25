import { useEffect, useState } from "react";
import { Bell, Coins, Loader2, Moon, Send, Sunrise, TimerReset } from "lucide-react";
import { api, apiErrorMessage } from "../lib/api";
import type { NotificationLog } from "../lib/types";

type Health = {
  status: string;
  database_connected: boolean;
  database_error: string | null;
  scheduler_running: boolean;
  jobs: { id: string; next_run: string }[];
  payday: { day: number; hour: number };
};

export default function NotificationsPage() {
  const [logs, setLogs] = useState<NotificationLog[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [message, setMessage] = useState("🔔 Test pesan dari Web Personal Assistant.");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");

  async function loadLogs() {
    try {
      const res = await api.get<NotificationLog[]>("/api/notifications/logs");
      setLogs(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function loadHealth() {
    try {
      const res = await api.get<Health>("/api/system/health");
      setHealth(res.data);
    } catch {
      setHealth(null);
    }
  }

  useEffect(() => {
    loadLogs();
    loadHealth();
  }, []);

  async function run(key: string, fn: () => Promise<unknown>, successMsg: string) {
    setBusy(key);
    setError("");
    setInfo("");
    try {
      await fn();
      setInfo(successMsg);
      await loadLogs();
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  const typeLabel: Record<string, string> = {
    morning_briefing: "Daily Briefing",
    evening_evaluation: "Evaluasi Sore",
    payday: "Tanggal Muda",
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold">
          <Bell size={22} className="text-brand-300" /> Notifikasi WhatsApp
        </h1>
        <p className="text-sm text-slate-400">
          Kirim manual, cek log pengiriman, dan uji integrasi Fonnte. Jadwal otomatis: briefing 07.00 & evaluasi 17.00 (Asia/Jakarta).
        </p>
      </div>

      {error && <p className="rounded-xl bg-rose-500/10 px-4 py-2 text-sm text-rose-300">{error}</p>}
      {info && <p className="rounded-xl bg-emerald-500/10 px-4 py-2 text-sm text-emerald-300">{info}</p>}

      <div className="card grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <p className="text-xs text-slate-400">Database</p>
          <p className={`mt-1 text-sm font-semibold ${health?.database_connected ? "text-emerald-300" : "text-rose-300"}`}>
            {health?.database_connected ? "Terhubung" : "Tidak terhubung"}
          </p>
        </div>
        <div>
          <p className="text-xs text-slate-400">Scheduler</p>
          <p className={`mt-1 text-sm font-semibold ${health?.scheduler_running ? "text-emerald-300" : "text-rose-300"}`}>
            {health?.scheduler_running ? "Aktif" : "Nonaktif"}
          </p>
        </div>
        <div>
          <p className="text-xs text-slate-400">Pengingat tanggal muda</p>
          <p className="mt-1 text-sm font-semibold">
            Tgl {health?.payday.day ?? "-"} · {String(health?.payday.hour ?? 0).padStart(2, "0")}.00
          </p>
        </div>
        <div>
          <p className="text-xs text-slate-400">Job berikutnya</p>
          <p className="mt-1 text-sm font-semibold">
            {health?.jobs?.[0]?.next_run ? health.jobs[0].next_run.slice(0, 16) : "—"}
          </p>
        </div>
      </div>

      {health && !health.database_connected && health.database_error && (
        <p className="rounded-xl bg-amber-500/10 px-4 py-2 text-xs text-amber-300">
          Koneksi database gagal: {health.database_error}
        </p>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card space-y-3">
          <h2 className="text-sm font-bold uppercase tracking-wide text-slate-300">Kirim Manual</h2>
          <textarea className="input min-h-[90px]" value={message} onChange={(e) => setMessage(e.target.value)} />
          <button
            className="btn-primary"
            disabled={busy !== null}
            onClick={() =>
              run("test", () => api.post("/api/notifications/test", { message }), "Pesan uji dikirim ke Fonnte.")
            }
          >
            {busy === "test" ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />} Kirim test
          </button>

          <div className="grid gap-2 border-t border-slate-800 pt-3 sm:grid-cols-4">
            <button
              className="btn-ghost !px-2 text-xs"
              disabled={busy !== null}
              onClick={() =>
                run("morning", () => api.post("/api/notifications/send/morning-briefing"), "Job daily briefing dijalankan.")
              }
            >
              <Sunrise size={14} /> Briefing
            </button>
            <button
              className="btn-ghost !px-2 text-xs"
              disabled={busy !== null}
              onClick={() =>
                run("evening", () => api.post("/api/notifications/send/evening-evaluation"), "Job evaluasi sore dijalankan.")
              }
            >
              <Moon size={14} /> Evaluasi
            </button>
            <button
              className="btn-ghost !px-2 text-xs"
              disabled={busy !== null}
              onClick={() => run("payday", () => api.post("/api/notifications/send/payday"), "Pengingat tanggal muda dijalankan.")}
            >
              <Coins size={14} /> Tanggal muda
            </button>
            <button
              className="btn-ghost !px-2 text-xs"
              disabled={busy !== null}
              onClick={() => run("catchup", () => api.post("/api/notifications/catch-up"), "Cek catch-up dijalankan.")}
            >
              <TimerReset size={14} /> Catch-up
            </button>
          </div>
        </section>

        <section className="card">
          <h2 className="mb-3 text-sm font-bold uppercase tracking-wide text-slate-300">Log Pengiriman</h2>
          <div className="space-y-2">
            {logs.length === 0 && <p className="py-6 text-center text-sm text-slate-500">Belum ada log.</p>}
            {logs.map((log) => (
              <div key={log.id} className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/40 px-3 py-2">
                <div>
                  <p className="text-sm font-semibold">{typeLabel[log.message_type] ?? log.message_type}</p>
                  <p className="text-xs text-slate-500">{log.notification_date}</p>
                </div>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                    log.status === "sent" ? "bg-emerald-500/15 text-emerald-300" : "bg-rose-500/15 text-rose-300"
                  }`}
                >
                  {log.status}
                </span>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
