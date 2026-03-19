import { Outlet, Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { LogOut, Film } from "lucide-react";

export function PublicLayout() {
  const { isAuthenticated, logout, user } = useAuth();
  
  return (
    <div className="min-h-screen bg-background flex flex-col font-sans text-gray-900">
      <header className="h-16 bg-white border-b border-gray-100 flex items-center px-6 justify-between shadow-sm sticky top-0 z-50">
        <div className="flex items-center gap-2">
          <Film className="w-6 h-6 text-primary" />
          <Link to="/" className="text-xl font-extrabold tracking-tight text-primary">BookDistrict</Link>
        </div>
        <nav className="flex items-center gap-6 font-medium text-sm">
          <Link to="/movies" className="hover:text-primary transition-colors">Movies</Link>
          <Link to="/theaters" className="hover:text-primary transition-colors">Theaters</Link>
          
          <div className="w-px h-6 bg-gray-200 mx-2"></div>
          
          {isAuthenticated ? (
            <div className="flex items-center gap-4">
              <Link to={user?.role === "ADMIN" ? "/admin/dashboard" : user?.role === "MULTIPLEX_OWNER" ? "/owner/dashboard" : "/dashboard"} className="text-primary hover:underline">
                Dashboard
              </Link>
              <button onClick={logout} className="text-gray-500 hover:text-red-500 flex items-center gap-1 transition-colors">
                <LogOut className="w-4 h-4" />
                Logout
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-3">
              <Link to="/login" className="px-4 py-2 text-primary font-bold hover:bg-gray-50 rounded-xl transition-colors">Login</Link>
              <Link to="/register" className="px-5 py-2 bg-primary text-white font-bold rounded-xl hover:bg-primary-light shadow-md shadow-primary/20 transition-all active:scale-95">Register</Link>
            </div>
          )}
        </nav>
      </header>
      <main className="flex-1 max-w-7xl w-full mx-auto p-6 md:p-8">
        <Outlet />
      </main>
      <footer className="py-8 text-center text-gray-400 text-sm border-t border-gray-100 bg-white">
        © {new Date().getFullYear()} BookDistrict. All rights reserved.
      </footer>
    </div>
  );
}

export function AuthLayout() {
  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="flex justify-center mb-8">
          <Link to="/" className="flex items-center gap-2">
            <div className="bg-primary p-2 rounded-xl shadow-lg">
              <Film className="w-6 h-6 text-white" />
            </div>
            <span className="text-2xl font-black tracking-tight text-primary">BookDistrict</span>
          </Link>
        </div>
        <div className="bg-white rounded-2xl shadow-xl shadow-gray-200/50 border border-gray-100 overflow-hidden">
          <Outlet />
        </div>
      </div>
    </div>
  );
}
