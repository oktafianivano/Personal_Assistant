import { useState } from "react";
import { CalendarClock, Check, Clock, SkipForward, X } from "lucide-react";
import { api, apiErrorMessage } from "../lib/api";
import { formatDate, todayISO } from "../lib/format";
import type { ScheduleItem } from "../lib/types";

const statusStyle: Record<ScheduleItem["status"], string> = {
  pending: "bg-amber-500/15 text-amber-300",
  done: "bg-emerald-500/15 text-emerald-300",
  skipped: "bg-slate-600/30 text-slate-300",
  rescheduled: "bg-sky-500/15 text-sky-300",
};

const statusLabel: Record<ScheduleItem["status"], string> = {
  pending: "Belum",
  done: "Selesai",
  skipped: "Dibatalkan",
  rescheduled: "Di-reschedule",
};

export default function ScheduleCard({
  item,
  onChanged,
  overdue = false,
}: {
  item: ScheduleItem;
  onChanged: () => void;
  overdue?: boolean;
}) {
  const [customDate, setCustomDate] = useState(item.scheduled_date);
  const [openReschedule, setOpenReschedule] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function setStatus(status: ScheduleItem["status"]) {
    setBusy(true);
    setError("");
    try {
      await api.patch(`/api/schedules/${item.id}/status`, { status });
      onChanged();
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function reschedule(date: string) {
    setBusy(true);
    setError("");
    try {
      await api.post(`/api/schedules/${item.id}/reschedule`, { new_date: date, new_time: item.scheduled_time });
      setOpenReschedule(false);
      onChanged();
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function tomorrow() {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    const offset = d.getTimezoneOffset();
    return new Date(d.getTime() - offset * 60000).toISOString().slice(0, 10);
  }

  return (
    <div className={`rounded-xl border p-3 ${overdue ? "border-rose-500/40 bg-rose-500/5" : "border-slate-800 bg-slate-900/50"}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className={`text-sm font-semibold ${item.status === "done" ? "text-slate-400 line-through" : ""}`}>
            {item.title}
          </p>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-400">
            <span className="rounded-md bg-slate-800 px-1.5 py-0.5">{item.item_type === "event" ? "Acara" : "Tugas"}</span>
            <span className="inline-flex items-center gap-1">
              <CalendarClock size={12} /> {formatDate(item.scheduled_date)}
            </span>
            {item.scheduled_time && (
              <span className="inline-flex items-center gap-1">
                <Clock size={12} /> {item.scheduled_time}
              </span>
            )}
            {item.reschedule_count > 0 && <span>digeser {item.reschedule_count}x</span>}
          </div>
        </div>
        <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${statusStyle[item.status]}`}>
          {statusLabel[item.status]}
        </span>
      </div>

      {item.description && <p className="mt-2 text-xs text-slate-400">{item.description}</p>}

      <div className="mt-3 flex flex-wrap gap-2">
        <button className="btn-ghost !px-3 !py-1 text-xs" disabled={busy || item.status === "done"} onClick={() => setStatus("done")}>
          <Check size={14} /> Selesai
        </button>
        <button
          className="btn-ghost !px-3 !py-1 text-xs"
          disabled={busy}
          onClick={() => reschedule(tomorrow())}
          title="Geser ke besok"
        >
          <SkipForward size={14} /> Besok
        </button>
        <button className="btn-ghost !px-3 !py-1 text-xs" disabled={busy} onClick={() => setOpenReschedule((v) => !v)}>
          <CalendarClock size={14} /> Tanggal lain
        </button>
        <button
          className="btn-ghost !px-3 !py-1 text-xs text-rose-300 hover:border-rose-500"
          disabled={busy || item.status === "skipped"}
          onClick={() => setStatus("skipped")}
        >
          <X size={14} /> Batalkan
        </button>
      </div>

      {openReschedule && (
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <input type="date" min={todayISO()} className="input !w-auto" value={customDate} onChange={(e) => setCustomDate(e.target.value)} />
          <button className="btn-primary !px-3 !py-1 text-xs" disabled={busy} onClick={() => reschedule(customDate)}>
            Simpan
          </button>
        </div>
      )}

      {error && <p className="mt-2 text-xs text-rose-300">{error}</p>}
    </div>
  );
}
