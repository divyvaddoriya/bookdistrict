import { Outlet, Link, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import {
  LayoutDashboard, Film, Building2, MonitorPlay, Ticket,
  Users, BarChart3, LogOut, ChevronRight, Star
} from "lucide-react";
import { clsx } from "clsx";

function SidebarLink({ to, icon: Icon, label }: { to: string; icon: any; label: string }) {
  const { pathname } = useLocation();
  const active = pathname === to || pathname.startsWith(to + "/");
  return (
    <Link
      to={to}
      className={clsx(
        "flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-semibold transition-all",
        active
          ? "bg-primary text-white shadow-md shadow-primary/30"
          : "text-gray-500 hover:bg-gray-100 hover:text-gray-900"
      )}
    >
      <Icon className="w-4 h-4 flex-shrink-0" />
      {label}
      {active && <ChevronRight className="w-3.5 h-3.5 ml-auto" />}
    </Link>
  );
}

const NAV_CONFIG = {
  USER: [
    { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
    { to: "/tickets", icon: Ticket, label: "My Tickets" },
  ],
  MULTIPLEX_OWNER: [
    { to: "/owner/dashboard", icon: BarChart3, label: "Analytics" },
    { to: "/owner/theaters", icon: Building2, label: "My Theaters" },
    { to: "/owner/movies", icon: Film, label: "Movies" },
    { to: "/owner/shows", icon: MonitorPlay, label: "Shows" },
  ],
  ADMIN: [
    { to: "/admin/dashboard", icon: BarChart3, label: "Platform Stats" },
    { to: "/admin/users", icon: Users, label: "Manage Users" },
    { to: "/admin/theaters", icon: Building2, label: "All Theaters" },
  ],
  HOST: [],
};

export function DashboardLayout() {
  const { user, logout } = useAuth();
  const role = user?.role as keyof typeof NAV_CONFIG;
  const navItems = NAV_CONFIG[role] ?? [];

  const roleLabel = {
    USER: "Customer",
    MULTIPLEX_OWNER: "Theater Owner",
    ADMIN: "Platform Admin",
    HOST: "Host",
  }[role] ?? role;

  const roleBadgeColor = {
    ADMIN: "bg-purple-100 text-purple-700",
    MULTIPLEX_OWNER: "bg-teal-100 text-teal-700",
    USER: "bg-blue-100 text-blue-700",
    HOST: "bg-orange-100 text-orange-700",
  }[role] ?? "bg-gray-100 text-gray-700";

  return (
    <div className="min-h-screen bg-gray-50 flex">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-gray-100 flex flex-col fixed h-full shadow-sm z-30">
        <div className="p-5 border-b border-gray-100">
          <Link to="/" className="flex items-center gap-2">
            <div className="bg-primary p-1.5 rounded-lg">
              <Star className="w-4 h-4 text-white" />
            </div>
            <span className="text-lg font-black text-primary tracking-tight">BookDistrict</span>
          </Link>
        </div>

        <div className="p-4 border-b border-gray-100">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-sm">
              {user?.id?.slice(0, 2).toUpperCase() ?? "U"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-bold text-gray-900 truncate">My Account</p>
              <span className={clsx("text-[10px] font-semibold px-1.5 py-0.5 rounded-md", roleBadgeColor)}>{roleLabel}</span>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {navItems.map((item) => (
            <SidebarLink key={item.to} {...item} />
          ))}
        </nav>

        <div className="p-3 border-t border-gray-100">
          <Link to="/movies" className="flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-semibold text-gray-500 hover:bg-gray-100 hover:text-gray-900 transition-all">
            <Film className="w-4 h-4" />Browse Movies
          </Link>
          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-semibold text-red-500 hover:bg-red-50 transition-all"
          >
            <LogOut className="w-4 h-4" />Sign Out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 ml-64 p-8 min-h-screen">
        <Outlet />
      </main>
    </div>
  );
}
