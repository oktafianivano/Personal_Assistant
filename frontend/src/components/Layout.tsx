import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Bell,
  CalendarDays,
  Heart,
  LayoutDashboard,
  LogOut,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import { useAuth } from "../services/auth";

const navItems = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/schedules", label: "Jadwal & Tugas", icon: CalendarDays },
  { to: "/finance", label: "Keuangan", icon: Wallet },
  { to: "/wishlist", label: "Wishlist", icon: Heart },
  { to: "/vault", label: "Vault Akun", icon: ShieldCheck },
  { to: "/notifications", label: "Notifikasi WA", icon: Bell },
];

export default function Layout() {
  const { username, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-950 lg:flex">
      <aside className="border-b border-slate-800 bg-slate-900/60 px-4 py-4 lg:w-64 lg:border-b-0 lg:border-r">
        <div className="mb-6 flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-lg font-bold">W</div>
          <div>
            <p className="text-sm font-bold leading-tight">Web Personal</p>
            <p className="text-xs text-slate-400">Assistant</p>
          </div>
        </div>

        <nav className="flex gap-1 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex shrink-0 items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium transition ${
                  isActive ? "bg-brand-600 text-white" : "text-slate-300 hover:bg-slate-800"
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-6 hidden items-center justify-between border-t border-slate-800 pt-4 lg:flex">
          <div>
            <p className="text-xs text-slate-500">Login sebagai</p>
            <p className="text-sm font-semibold">{username}</p>
          </div>
          <button
            className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-800 hover:text-rose-400"
            title="Keluar"
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            <LogOut size={18} />
          </button>
        </div>
      </aside>

      <main className="flex-1 px-4 py-6 lg:px-8">
        <div className="mx-auto w-full max-w-6xl">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
