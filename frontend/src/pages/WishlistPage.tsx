import { useEffect, useState } from "react";
import { CheckCircle2, Heart, Plus, Trash2 } from "lucide-react";
import { api, apiErrorMessage } from "../lib/api";
import { rupiah } from "../lib/format";
import type { WishlistItem } from "../lib/types";

export default function WishlistPage() {
  const [items, setItems] = useState<WishlistItem[]>([]);
  const [title, setTitle] = useState("");
  const [price, setPrice] = useState("");
  const [priority, setPriority] = useState("Prioritas Menengah");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    try {
      const res = await api.get<WishlistItem[]>("/api/finance/wishlist");
      setItems(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function addItem(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post("/api/finance/wishlist", {
        title: title.trim(),
        estimated_price: Number(price),
        priority,
      });
      setTitle("");
      setPrice("");
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function setStatus(id: number, status: WishlistItem["status"]) {
    try {
      await api.patch(`/api/finance/wishlist/${id}/status`, { status });
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function remove(id: number) {
    if (!confirm("Hapus dari wishlist?")) return;
    try {
      await api.delete(`/api/finance/wishlist/${id}`);
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  const total = items.filter((i) => i.status === "pending").reduce((a, b) => a + b.estimated_price, 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Wishlist</h1>
        <p className="text-sm text-slate-400">Daftar keinginan dengan estimasi harga dan prioritas.</p>
      </div>

      {error && <p className="rounded-xl bg-rose-500/10 px-4 py-2 text-sm text-rose-300">{error}</p>}

      <form onSubmit={addItem} className="card grid gap-3 sm:grid-cols-4">
        <div className="sm:col-span-2">
          <label className="label">Nama barang</label>
          <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="Keyboard mekanik" />
        </div>
        <div>
          <label className="label">Estimasi harga</label>
          <input type="number" min={1} className="input" value={price} onChange={(e) => setPrice(e.target.value)} required />
        </div>
        <div>
          <label className="label">Prioritas</label>
          <select className="input" value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option>Perlu</option>
            <option>Prioritas Menengah</option>
            <option>Bisa Nanti</option>
          </select>
        </div>
        <div className="sm:col-span-4">
          <button className="btn-primary" disabled={busy || !title.trim()}>
            <Plus size={16} /> Tambah ke wishlist
          </button>
        </div>
      </form>

      <div className="card">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-bold uppercase tracking-wide text-slate-300">Daftar Keinginan</h2>
          <span className="text-xs text-slate-400">
            Total pending: <span className="font-semibold text-slate-200">{rupiah(total)}</span>
          </span>
        </div>

        <div className="space-y-2">
          {items.length === 0 && <p className="py-6 text-center text-sm text-slate-500">Wishlist masih kosong.</p>}
          {items.map((item) => (
            <div key={item.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/40 p-3">
              <div className="min-w-0">
                <p className={`text-sm font-semibold ${item.status !== "pending" ? "text-slate-500 line-through" : ""}`}>
                  {item.title}
                </p>
                <p className="mt-1 flex items-center gap-2 text-xs text-slate-400">
                  <span className="inline-flex items-center gap-1">
                    <Heart size={12} /> {item.priority}
                  </span>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5">{item.status}</span>
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold">{rupiah(item.estimated_price)}</span>
                <button className="btn-ghost !px-2 !py-1 text-xs" onClick={() => setStatus(item.id, "purchased")}>
                  <CheckCircle2 size={14} /> Beli
                </button>
                <button className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-800 hover:text-rose-400" onClick={() => remove(item.id)}>
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
