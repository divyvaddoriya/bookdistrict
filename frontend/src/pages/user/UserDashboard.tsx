import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";
import { Ticket, Film, Calendar, CheckCircle2, Clock } from "lucide-react";

interface Booking {
  id: string;
  show_id: string;
  status: string;
  total_amount_cents: number;
  created_at: string;
}

interface UserBookingsResponse {
  bookings: Booking[];
}

const STATUS_STYLE: Record<string, string> = {
  CONFIRMED: "bg-green-100 text-green-700",
  PENDING: "bg-yellow-100 text-yellow-700",
  CANCELLED: "bg-red-100 text-red-700",
};

export function UserDashboard() {
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    api
      .get<UserBookingsResponse>("/api/bookings")
      .then(({ data }) => setBookings(data.bookings ?? []))
      .catch(() => {})
      .finally(() => setIsLoading(false));
  }, []);

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-3xl font-black text-gray-900">My Dashboard</h1>
        <p className="text-gray-500 mt-1">View your recent bookings and tickets</p>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
        {[
          { label: "Total Bookings", value: bookings.length, icon: Ticket, color: "text-primary" },
          { label: "Confirmed", value: bookings.filter(b => b.status === "CONFIRMED").length, icon: CheckCircle2, color: "text-green-600" },
          { label: "Pending", value: bookings.filter(b => b.status === "PENDING").length, icon: Clock, color: "text-yellow-600" },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="bg-white rounded-2xl border border-gray-100 shadow-sm p-6 flex items-center gap-4">
            <div className={`w-12 h-12 rounded-xl bg-gray-50 flex items-center justify-center ${color}`}>
              <Icon className="w-6 h-6" />
            </div>
            <div>
              <p className="text-2xl font-black text-gray-900">{isLoading ? "—" : value}</p>
              <p className="text-sm text-gray-500">{label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Quick action */}
      <div className="bg-gradient-to-r from-primary to-accent rounded-2xl p-6 mb-8 flex items-center justify-between">
        <div className="text-white">
          <h3 className="font-black text-lg">Ready to watch something?</h3>
          <p className="text-white/80 text-sm mt-1">Browse the latest movies and book your seats.</p>
        </div>
        <Link to="/movies" className="bg-white text-primary font-bold px-5 py-2.5 rounded-xl hover:bg-gray-50 transition-all shadow-lg flex-shrink-0">
          Browse Movies
        </Link>
      </div>

      {/* Bookings list */}
      <div>
        <h2 className="text-xl font-black text-gray-900 mb-4">Recent Bookings</h2>
        {isLoading ? (
          <div className="space-y-3">
            {[...Array(3)].map((_, i) => <div key={i} className="h-20 bg-gray-100 rounded-2xl animate-pulse" />)}
          </div>
        ) : bookings.length === 0 ? (
          <div className="bg-gray-50 rounded-2xl p-10 text-center border border-gray-100">
            <Film className="w-8 h-8 mx-auto mb-3 text-gray-300" />
            <p className="font-semibold text-gray-500">No bookings yet</p>
            <p className="text-sm text-gray-400 mt-1">Start by browsing movies!</p>
          </div>
        ) : (
          <div className="space-y-3">
            {bookings.map(b => (
              <div key={b.id} className="bg-white rounded-2xl border border-gray-100 p-5 flex items-center justify-between hover:shadow-md transition-shadow">
                <div className="flex items-center gap-4">
                  <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
                    <Ticket className="w-5 h-5 text-primary" />
                  </div>
                  <div>
                    <p className="font-bold text-gray-900 text-sm font-mono">{b.id.slice(0, 12)}...</p>
                    <p className="text-xs text-gray-400 flex items-center gap-1 mt-0.5">
                      <Calendar className="w-3 h-3" />
                      {new Date(b.created_at).toLocaleDateString("en-IN", { month: "short", day: "numeric", year: "numeric" })}
                    </p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="font-black text-primary">₹{(b.total_amount_cents / 100).toFixed(0)}</p>
                  <span className={`text-xs font-bold px-2 py-0.5 rounded-md mt-1 inline-block ${STATUS_STYLE[b.status] ?? "bg-gray-100 text-gray-600"}`}>
                    {b.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
