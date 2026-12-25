import { useEffect, useState } from "react";
import { Plus, RefreshCw, Trash2 } from "lucide-react";
import { api, apiErrorMessage } from "../lib/api";
import { todayISO } from "../lib/format";
import type { ScheduleItem } from "../lib/types";
import ScheduleCard from "../components/ScheduleCard";

export default function SchedulesPage() {
  const [date, setDate] = useState(todayISO());
  const [items, setItems] = useState<ScheduleItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [itemType, setItemType] = useState<"task" | "event">("task");
  const [time, setTime] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const res = await api.get<ScheduleItem[]>("/api/schedules/", { params: { target_date: date } });
      setItems(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [date]);

  async function addItem(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    setBusy(true);
    setError("");
    try {
      await api.post("/api/schedules/", {
        title: title.trim(),
        description: description.trim() || null,
        item_type: itemType,
        scheduled_date: date,
        scheduled_time: time || null,
      });
      setTitle("");
      setDescription("");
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
          <h1 className="text-2xl font-bold">Jadwal & Tugas</h1>
          <p className="text-sm text-slate-400">Kelola acara bertanggal dan to-do harian.</p>
        </div>
        <div className="flex gap-2">
          <input type="date" className="input !w-auto" value={date} onChange={(e) => setDate(e.target.value)} />
          <button className="btn-ghost" onClick={load} disabled={loading}>
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          </button>
        </div>
      </div>

      {error && <p className="rounded-xl bg-rose-500/10 px-4 py-2 text-sm text-rose-300">{error}</p>}

      <form onSubmit={addItem} className="card grid gap-3 md:grid-cols-2">
        <div className="md:col-span-2">
          <label className="label">Judul tugas / acara</label>
          <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Contoh: Cuci baju / Bayar kos" required />
        </div>
        <div>
          <label className="label">Tipe</label>
          <select className="input" value={itemType} onChange={(e) => setItemType(e.target.value as "task" | "event")}>
            <option value="task">Tugas (to-do)</option>
            <option value="event">Acara (bertanggal/berjam)</option>
          </select>
        </div>
        <div>
          <label className="label">Jam (opsional)</label>
          <input type="time" className="input" value={time} onChange={(e) => setTime(e.target.value)} />
        </div>
        <div className="md:col-span-2">
          <label className="label">Catatan (opsional)</label>
          <textarea className="input min-h-[70px]" value={description} onChange={(e) => setDescription(e.target.value)} />
        </div>
        <div className="md:col-span-2">
          <button className="btn-primary" disabled={busy || !title.trim()}>
            <Plus size={16} /> Tambahkan ke {date}
          </button>
        </div>
      </form>

      <div className="space-y-2">
        {loading && <p className="text-sm text-slate-500">Memuat...</p>}
        {!loading && items.length === 0 && (
          <div className="card text-center text-sm text-slate-500">Belum ada item pada tanggal ini.</div>
        )}
        {items.map((item) => (
          <ScheduleCard key={item.id} item={item} onChanged={load} />
        ))}
      </div>

      <p className="flex items-center gap-2 text-xs text-slate-500">
        <Trash2 size={12} /> Item yang dibatalkan tetap tersimpan sebagai riwayat (status: skipped).
      </p>
    </div>
  );
}
