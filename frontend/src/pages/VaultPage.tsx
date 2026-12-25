import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Check,
  Copy,
  Download,
  Eye,
  EyeOff,
  FileUp,
  Pencil,
  Plus,
  Search,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";
import { api, apiErrorMessage } from "../services/api";
import { downloadFromApi } from "../utils/download";
import type { VaultAccount, VaultPreview } from "../types";

const CATEGORIES = ["Google", "Media Sosial", "Pesan", "Game", "E-Wallet", "Rekening Bank", "Lainnya"];

const splitIds = (text: string) =>
  text
    .split(/\n|,|;/)
    .map((s) => s.trim())
    .filter(Boolean);

type EditState = {
  id: number;
  account_category: string;
  account_name: string;
  identifiers: string;
  password: string;
  notes: string;
};

export default function VaultPage() {
  const [accounts, setAccounts] = useState<VaultAccount[]>([]);
  const [search, setSearch] = useState("");
  const [visible, setVisible] = useState<Record<number, boolean>>({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [ioMsg, setIoMsg] = useState("");
  const [preview, setPreview] = useState<VaultPreview | null>(null);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [editing, setEditing] = useState<EditState | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const [category, setCategory] = useState("Google");
  const [name, setName] = useState("");
  const [identifiers, setIdentifiers] = useState("");
  const [password, setPassword] = useState("");
  const [notes, setNotes] = useState("");

  async function load(term = search) {
    try {
      const res = await api.get<VaultAccount[]>("/vault/", { params: term ? { search: term } : {} });
      setAccounts(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  useEffect(() => {
    load("");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function addAccount(e: React.FormEvent) {
    e.preventDefault();
    const ids = splitIds(identifiers);
    if (!ids.length) {
      setError("Isi minimal satu identifier (email/username/no HP).");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await api.post("/vault/", {
        account_category: category,
        account_name: name.trim(),
        identifiers: ids,
        password,
        notes: notes.trim() || null,
      });
      setName("");
      setIdentifiers("");
      setPassword("");
      setNotes("");
      setIoMsg("Akun disimpan (terenkripsi).");
      await load("");
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function saveEdit(e: React.FormEvent) {
    e.preventDefault();
    if (!editing) return;
    const ids = splitIds(editing.identifiers);
    if (!ids.length) {
      setError("Minimal satu identifier.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await api.patch(`/vault/${editing.id}`, {
        account_category: editing.account_category,
        account_name: editing.account_name,
        identifiers: ids,
        password: editing.password || null,
        notes: editing.notes || null,
      });
      setEditing(null);
      setIoMsg("Akun diperbarui.");
      await load("");
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    if (!confirm("Hapus akun ini dari vault?")) return;
    try {
      await api.delete(`/vault/${id}`);
      await load();
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setIoMsg("Disalin ke clipboard.");
    } catch {
      setError("Gagal menyalin. Browser memblokir clipboard (butuh HTTPS/localhost).");
    }
  }

  async function importVault(file: File) {
    setError("");
    setIoMsg("");
    setPreview(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await api.post<VaultPreview>("/io/preview/vault", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setPendingFile(file);
      setPreview(res.data);
    } catch (err) {
      setError(apiErrorMessage(err, "Gagal membaca file."));
    } finally {
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function confirmImport() {
    if (!pendingFile) return;
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", pendingFile);
      const res = await api.post("/io/import/vault", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const { imported, skipped, skipped_rows } = res.data;
      setIoMsg(
        `Import selesai: ${imported} akun masuk (terenkripsi), ${skipped} dilewati.` +
          (skipped_rows?.length ? " " + skipped_rows[0] : "")
      );
      setPreview(null);
      setPendingFile(null);
      await load("");
    } catch (err) {
      setError(apiErrorMessage(err, "Gagal mengimpor vault."));
    } finally {
      setBusy(false);
    }
  }

  async function deleteAll() {
    if (!confirm("Hapus SEMUA akun di vault? Tindakan ini tidak bisa dibatalkan.")) return;
    if (prompt("Ketik HAPUS untuk konfirmasi") !== "HAPUS") return;
    try {
      const res = await api.delete("/vault/all", { params: { confirm: "HAPUS" } });
      setIoMsg(`${res.data.deleted} akun dihapus.`);
      await load("");
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold">
          <ShieldCheck size={22} className="text-emerald-400" /> Vault Akun
        </h1>
        <p className="text-sm text-slate-400">
          Password disimpan terenkripsi AES-256-GCM. Satu akun bisa punya beberapa identifier (login pakai no HP{" "}
          <i>atau</i> email) dengan satu password.
        </p>
      </div>

      {error && <p className="rounded-xl bg-rose-500/10 px-4 py-2 text-sm text-rose-300">{error}</p>}
      {ioMsg && <p className="rounded-xl bg-emerald-500/10 px-4 py-2 text-sm text-emerald-300">{ioMsg}</p>}

      <div className="card flex flex-wrap items-center gap-2">
        <span className="mr-1 text-xs font-semibold uppercase tracking-wide text-slate-400">Migrasi Excel</span>
        <button
          className="btn-ghost !px-3 !py-1.5 text-xs"
          onClick={() => downloadFromApi("/io/template/vault", "template-vault.xlsx")}
        >
          <Download size={14} /> Template akun
        </button>
        <button className="btn-ghost !px-3 !py-1.5 text-xs" onClick={() => fileRef.current?.click()}>
          <FileUp size={14} /> Import akun
        </button>
        <button className="btn-ghost !px-3 !py-1.5 text-xs text-rose-300 hover:border-rose-500" onClick={deleteAll}>
          <Trash2 size={14} /> Hapus semua
        </button>
        <input
          ref={fileRef}
          type="file"
          accept=".xlsx,.xlsm"
          className="hidden"
          onChange={(e) => e.target.files?.[0] && importVault(e.target.files[0])}
        />
        <span className="ml-auto text-xs text-slate-500">File dibaca dulu (preview) sebelum disimpan.</span>
      </div>

      {preview && (
        <div className="card space-y-3 border-brand-600/40">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold uppercase tracking-wide text-brand-200">Preview Import</h2>
              <p className="text-xs text-slate-400">
                {preview.total_read} akun terbaca Â· {preview.ready} siap diimpor Â·{" "}
                {preview.with_multiple_identifiers} akun dengan &gt;1 identifier
                {preview.without_password > 0 && ` Â· ${preview.without_password} tanpa password`}
              </p>
            </div>
            <div className="flex gap-2">
              <button className="btn-primary !px-3 !py-1.5 text-xs" disabled={busy || preview.ready === 0} onClick={confirmImport}>
                {busy ? "Menyimpan..." : `Impor ${preview.ready} akun`}
              </button>
              <button
                className="btn-ghost !px-3 !py-1.5 text-xs"
                onClick={() => {
                  setPreview(null);
                  setPendingFile(null);
                }}
              >
                <X size={14} /> Batal
              </button>
            </div>
          </div>

          {preview.warning_count > 0 && (
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-3">
              <p className="flex items-center gap-2 text-xs font-semibold text-amber-300">
                <AlertTriangle size={14} /> {preview.warning_count} akun perlu dicek
              </p>
              <ul className="mt-1 space-y-0.5 text-xs text-amber-200/80">
                {preview.warnings.slice(0, 5).map((w) => (
                  <li key={w.row}>
                    Baris {w.row} ({w.name}): {w.issues.join(", ")}
                  </li>
                ))}
                {preview.warnings.length > 5 && <li>â€¦dan {preview.warnings.length - 5} lainnya</li>}
              </ul>
            </div>
          )}

          <div className="max-h-72 overflow-auto rounded-xl border border-slate-800">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-slate-900 text-slate-400">
                <tr>
                  <th className="px-2 py-1.5">Baris</th>
                  <th className="px-2 py-1.5">Kategori</th>
                  <th className="px-2 py-1.5">Nama Akun</th>
                  <th className="px-2 py-1.5">Identifier</th>
                  <th className="px-2 py-1.5">Password</th>
                  <th className="px-2 py-1.5">Catatan</th>
                </tr>
              </thead>
              <tbody>
                {preview.preview.map((r) => (
                  <tr key={r.row} className="border-t border-slate-800/70">
                    <td className="px-2 py-1.5 text-slate-500">{r.rows.join("-")}</td>
                    <td className="px-2 py-1.5">{r.category}</td>
                    <td className="px-2 py-1.5">{r.name}</td>
                    <td className="max-w-[220px] px-2 py-1.5">
                      <div className="flex flex-wrap gap-1">
                        {r.identifiers.map((id) => (
                          <span key={id} className="rounded bg-slate-800 px-1.5 py-0.5">
                            {id}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-2 py-1.5 font-mono">{r.password_masked}</td>
                    <td className="max-w-[140px] truncate px-2 py-1.5 text-slate-400">{r.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="flex items-center gap-1 text-xs text-slate-500">
            <Check size={12} /> Password disamarkan; data asli hanya dienkripsi di database.
          </p>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_1.2fr]">
        <form onSubmit={addAccount} className="card space-y-3">
          <h2 className="text-sm font-bold uppercase tracking-wide text-slate-300">Tambah Akun</h2>
          <div>
            <label className="label">Kategori akun</label>
            <select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
              {CATEGORIES.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Nama akun</label>
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} required placeholder="Contoh: WhatsApp utama" />
          </div>
          <div>
            <label className="label">Email / Username / No. HP</label>
            <textarea
              className="input min-h-[64px]"
              value={identifiers}
              onChange={(e) => setIdentifiers(e.target.value)}
              placeholder={"Bisa lebih dari satu, satu per baris:\n08123456789\nnama@email.com"}
            />
            <p className="mt-1 text-[11px] text-slate-500">
              Semua identifier memakai password yang sama (mis. login pakai nomor ATAU email).
            </p>
          </div>
          <div>
            <label className="label">Password / PIN</label>
            <input type="password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </div>
          <div>
            <label className="label">Catatan (opsional)</label>
            <textarea className="input min-h-[60px]" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          <button className="btn-primary" disabled={busy}>
            <Plus size={16} /> Simpan terenkripsi
          </button>
        </form>

        <section className="card">
          <div className="mb-3 flex gap-2">
            <div className="relative flex-1">
              <Search size={16} className="absolute left-3 top-2.5 text-slate-500" />
              <input
                className="input pl-9"
                placeholder="Cari nama, kategori, email, no HP..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && load(search)}
              />
            </div>
            <button className="btn-ghost" onClick={() => load(search)}>
              Cari
            </button>
          </div>

          <div className="space-y-2">
            {accounts.length === 0 && <p className="py-6 text-center text-sm text-slate-500">Belum ada akun tersimpan.</p>}
            {accounts.map((acc) => (
              <div key={acc.id} className="rounded-xl border border-slate-800 bg-slate-950/40 p-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold">{acc.account_name}</p>
                    <p className="text-xs text-slate-400">{acc.account_category}</p>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-brand-300"
                      title="Edit akun"
                      onClick={() =>
                        setEditing({
                          id: acc.id,
                          account_category: acc.account_category,
                          account_name: acc.account_name,
                          identifiers: acc.identifiers.join("\n"),
                          password: "",
                          notes: acc.notes ?? "",
                        })
                      }
                    >
                      <Pencil size={14} />
                    </button>
                    <button className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-800 hover:text-rose-400" onClick={() => remove(acc.id)}>
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>

                <div className="mt-2 flex flex-wrap gap-1">
                  {acc.identifiers.map((id) => (
                    <button
                      key={id}
                      className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2 py-0.5 text-xs text-slate-300 hover:bg-slate-800"
                      title="Salin identifier"
                      onClick={() => copy(id)}
                    >
                      {id} <Copy size={10} />
                    </button>
                  ))}
                  {acc.identifiers.length > 1 && (
                    <span className="rounded-full bg-brand-600/20 px-2 py-0.5 text-[10px] font-semibold text-brand-200">
                      {acc.identifiers.length} cara login
                    </span>
                  )}
                </div>

                <div className="mt-2 flex items-center gap-2">
                  <code className="flex-1 truncate rounded-lg bg-slate-900 px-2 py-1 text-xs text-slate-300">
                    {visible[acc.id] ? acc.password || "(belum diisi)" : "â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢"}
                  </code>
                  {!acc.password && (
                    <span className="rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
                      kosong
                    </span>
                  )}
                  <button
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800"
                    onClick={() => setVisible((v) => ({ ...v, [acc.id]: !v[acc.id] }))}
                    title={visible[acc.id] ? "Sembunyikan" : "Tampilkan"}
                  >
                    {visible[acc.id] ? <EyeOff size={14} /> : <Eye size={14} />}
                  </button>
                  <button className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800" onClick={() => copy(acc.password)} title="Salin password">
                    <Copy size={14} />
                  </button>
                </div>
                {acc.notes && <p className="mt-2 text-xs text-slate-500">{acc.notes}</p>}

                {editing?.id === acc.id && (
                  <form onSubmit={saveEdit} className="mt-3 space-y-2 rounded-xl border border-brand-600/40 bg-slate-900/60 p-3">
                    <div className="grid gap-2 sm:grid-cols-2">
                      <div>
                        <label className="label">Kategori</label>
                        <input
                          className="input"
                          value={editing.account_category}
                          onChange={(e) => setEditing({ ...editing, account_category: e.target.value })}
                        />
                      </div>
                      <div>
                        <label className="label">Nama akun</label>
                        <input
                          className="input"
                          value={editing.account_name}
                          onChange={(e) => setEditing({ ...editing, account_name: e.target.value })}
                        />
                      </div>
                    </div>
                    <div>
                      <label className="label">Identifier (satu per baris)</label>
                      <textarea
                        className="input min-h-[64px]"
                        value={editing.identifiers}
                        onChange={(e) => setEditing({ ...editing, identifiers: e.target.value })}
                      />
                    </div>
                    <div>
                      <label className="label">Password baru (kosongkan bila tidak diubah)</label>
                      <input
                        type="password"
                        className="input"
                        value={editing.password}
                        onChange={(e) => setEditing({ ...editing, password: e.target.value })}
                        placeholder="â€¢â€¢â€¢â€¢â€¢â€¢"
                      />
                    </div>
                    <div>
                      <label className="label">Catatan</label>
                      <textarea
                        className="input min-h-[50px]"
                        value={editing.notes}
                        onChange={(e) => setEditing({ ...editing, notes: e.target.value })}
                      />
                    </div>
                    <div className="flex gap-2">
                      <button className="btn-primary !px-3 !py-1.5 text-xs" disabled={busy}>
                        <Check size={14} /> Simpan perubahan
                      </button>
                      <button type="button" className="btn-ghost !px-3 !py-1.5 text-xs" onClick={() => setEditing(null)}>
                        <X size={14} /> Batal
                      </button>
                    </div>
                  </form>
                )}
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
