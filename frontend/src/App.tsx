import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./services/auth";
import Layout from "./components/Layout";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import SchedulesPage from "./pages/SchedulesPage";
import FinancePage from "./pages/FinancePage";
import WishlistPage from "./pages/WishlistPage";
import VaultPage from "./pages/VaultPage";
import NotificationsPage from "./pages/NotificationsPage";

function Loading() {
  return <div className="flex min-h-screen items-center justify-center text-sm text-slate-400">Memuat sesi...</div>;
}

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { username, loading } = useAuth();
  if (loading) return <Loading />;
  if (!username) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  const { username, loading } = useAuth();

  return (
    <Routes>
      <Route
        path="/login"
        element={loading ? <Loading /> : username ? <Navigate to="/" replace /> : <LoginPage />}
      />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route path="/" element={<DashboardPage />} />
        <Route path="/schedules" element={<SchedulesPage />} />
        <Route path="/finance" element={<FinancePage />} />
        <Route path="/wishlist" element={<WishlistPage />} />
        <Route path="/vault" element={<VaultPage />} />
        <Route path="/notifications" element={<NotificationsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
