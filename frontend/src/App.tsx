import { Routes, Route } from "react-router-dom";
import { ProtectedRoute, PublicOnlyRoute } from "./components/ProtectedRoutes";
import { PublicLayout, AuthLayout } from "./components/layouts/SharedLayouts";
import { DashboardLayout } from "./components/layouts/DashboardLayout";
import { Login } from "./pages/auth/Login";
import { Register } from "./pages/auth/Register";
import { Home } from "./pages/public/Home";
import { Movies } from "./pages/public/Movies";
import { MovieDetails } from "./pages/public/MovieDetails";
import { SeatSelectionPage } from "./pages/user/SeatSelectionPage";
import { Checkout } from "./pages/user/Checkout";
import { UserDashboard } from "./pages/user/UserDashboard";
import { UserProfile } from "./pages/user/UserProfile";
import { OwnerDashboard } from "./pages/owner/OwnerDashboard";
import { OwnerBookings } from "./pages/owner/OwnerBookings";
import { SeatConfigurationPage } from "./pages/owner/SeatConfigurationPage";
import { AdminDashboard } from "./pages/admin/AdminDashboard";
import { AdminMultiplex } from "./pages/admin/AdminMultiplex";
import { AdminMovies } from "./pages/admin/AdminMovies";
import { AdminSettings } from "./pages/admin/AdminSettings";

import "./App.css";

export default function App() {
  return (
    <Routes>
      {/* ────── Public Routes ────── */}
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/movies" element={<Movies />} />
        <Route path="/movies/:id" element={<MovieDetails />} />
        <Route path="/theaters" element={<div className="text-center py-12 text-gray-400 font-semibold">Theaters listing coming soon!</div>} />
        <Route path="/search" element={<div className="text-center py-12 text-gray-400 font-semibold">Search coming soon!</div>} />
      </Route>

      {/* ────── Auth Routes (redirect if already logged in) ────── */}
      <Route element={<PublicOnlyRoute />}>
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>
      </Route>

      {/* ────── User Routes ────── */}
      <Route element={<ProtectedRoute allowedRoles={["USER"]} />}>
        <Route element={<DashboardLayout />}>
          <Route path="/dashboard" element={<UserDashboard />} />
          <Route path="/tickets" element={<UserDashboard />} />
          <Route path="/profile" element={<UserProfile />} />
        </Route>
        {/* Booking flow — no sidebar */}
        <Route path="/booking/:showId" element={<SeatSelectionPage />} />
        <Route path="/checkout/:bookingId" element={<Checkout />} />
      </Route>

      {/* ────── Owner Routes ────── */}
      <Route element={<ProtectedRoute allowedRoles={["MULTIPLEX_OWNER"]} requireApproval={true} />}>
        <Route element={<DashboardLayout />}>
          <Route path="/owner/dashboard" element={<OwnerDashboard />} />
          <Route path="/owner/theaters" element={<OwnerDashboard />} />
          <Route path="/owner/movies" element={<OwnerDashboard />} />
          <Route path="/owner/shows" element={<OwnerDashboard />} />
          <Route path="/owner/bookings" element={<OwnerBookings />} />
        </Route>
        {/* Seat configuration - no sidebar */}
        <Route path="/owner/screens/:screenId/seats" element={<SeatConfigurationPage />} />
      </Route>

      {/* ────── Admin Routes ────── */}
      <Route element={<ProtectedRoute allowedRoles={["ADMIN"]} />}>
        <Route element={<DashboardLayout />}>
          <Route path="/admin/dashboard" element={<AdminDashboard />} />
          <Route path="/admin/users" element={<AdminDashboard />} />
          <Route path="/admin/theaters" element={<AdminDashboard />} />
          <Route path="/admin/multiplex" element={<AdminMultiplex />} />
          <Route path="/admin/movies" element={<AdminMovies />} />
          <Route path="/admin/settings" element={<AdminSettings />} />
        </Route>
      </Route>

      {/* ────── 404 ────── */}
      <Route path="*" element={
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
          <div className="text-center">
            <p className="text-8xl font-black text-gray-200 mb-4">404</p>
            <p className="text-gray-500 font-semibold">Page not found</p>
            <a href="/" className="inline-block mt-4 px-6 py-2 bg-primary text-white font-bold rounded-xl hover:bg-primary-light transition-all">Go Home</a>
          </div>
        </div>
      } />
    </Routes>
  );
}
