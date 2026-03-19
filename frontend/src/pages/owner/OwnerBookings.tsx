import { useState, useEffect } from "react";
import { Calendar, DollarSign, Users, TrendingUp, Download, Search } from "lucide-react";
import { api } from "../../lib/api";

interface Booking {
  id: string;
  user_name: string;
  user_email: string;
  movie_title: string;
  theater_name: string;
  screen_name: string;
  show_time: string;
  seats: string[];
  total_amount_cents: number;
  status: string;
  created_at: string;
}

interface BookingStats {
  total_bookings: number;
  total_revenue_cents: number;
  today_bookings: number;
  today_revenue_cents: number;
}

export function OwnerBookings() {
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [stats, setStats] = useState<BookingStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [dateFilter, setDateFilter] = useState<string>("ALL");

  useEffect(() => {
    fetchBookings();
    fetchStats();
  }, []);

  const fetchBookings = async () => {
    try {
      setIsLoading(true);
      const response = await api.get("/owner/bookings");
      setBookings(response.data);
    } catch (error) {
      console.error("Failed to fetch bookings:", error);
    } finally {
      setIsLoading(false);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await api.get("/stats/owner");
      setStats(response.data);
    } catch (error) {
      console.error("Failed to fetch stats:", error);
    }
  };

  const formatCurrency = (cents: number) => {
    return `₹${(cents / 100).toFixed(2)}`;
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  };

  const formatTime = (dateString: string) => {
    return new Date(dateString).toLocaleTimeString("en-US", {
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "CONFIRMED":
        return "bg-green-100 text-green-700";
      case "PENDING":
        return "bg-yellow-100 text-yellow-700";
      case "CANCELLED":
        return "bg-red-100 text-red-700";
      default:
        return "bg-gray-100 text-gray-700";
    }
  };

  const filteredBookings = bookings.filter((booking) => {
    const matchesSearch =
      booking.user_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      booking.user_email.toLowerCase().includes(searchQuery.toLowerCase()) ||
      booking.movie_title.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesStatus = statusFilter === "ALL" || booking.status === statusFilter;

    const matchesDate = (() => {
      if (dateFilter === "ALL") return true;
      const bookingDate = new Date(booking.created_at);
      const today = new Date();
      if (dateFilter === "TODAY") {
        return bookingDate.toDateString() === today.toDateString();
      }
      if (dateFilter === "WEEK") {
        const weekAgo = new Date(today.getTime() - 7 * 24 * 60 * 60 * 1000);
        return bookingDate >= weekAgo;
      }
      if (dateFilter === "MONTH") {
        const monthAgo = new Date(today.getTime() - 30 * 24 * 60 * 60 * 1000);
        return bookingDate >= monthAgo;
      }
      return true;
    })();

    return matchesSearch && matchesStatus && matchesDate;
  });

  if (isLoading) {
    return (
      <div className="p-8">
        <div className="space-y-6">
          <div className="h-12 bg-gray-100 rounded-2xl animate-pulse" />
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-32 bg-gray-100 rounded-3xl animate-pulse" />
            ))}
          </div>
          <div className="h-96 bg-gray-100 rounded-3xl animate-pulse" />
        </div>
      </div>
    );
  }

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-4xl font-black text-gray-900 mb-2">Bookings & Revenue</h1>
        <p className="text-gray-500 font-medium">Track all bookings and revenue for your theaters</p>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-shadow">
            <div className="w-14 h-14 rounded-2xl bg-blue-50 flex items-center justify-center mb-4">
              <Users className="w-7 h-7 text-blue-500" />
            </div>
            <p className="text-3xl font-black text-gray-900 mb-1">{stats.total_bookings}</p>
            <p className="text-sm text-gray-500 font-medium">Total Bookings</p>
          </div>

          <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-shadow">
            <div className="w-14 h-14 rounded-2xl bg-green-50 flex items-center justify-center mb-4">
              <DollarSign className="w-7 h-7 text-green-500" />
            </div>
            <p className="text-3xl font-black text-gray-900 mb-1">{formatCurrency(stats.total_revenue_cents)}</p>
            <p className="text-sm text-gray-500 font-medium">Total Revenue</p>
          </div>

          <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-shadow">
            <div className="w-14 h-14 rounded-2xl bg-purple-50 flex items-center justify-center mb-4">
              <Calendar className="w-7 h-7 text-purple-500" />
            </div>
            <p className="text-3xl font-black text-gray-900 mb-1">{stats.today_bookings}</p>
            <p className="text-sm text-gray-500 font-medium">Today's Bookings</p>
          </div>

          <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-shadow">
            <div className="w-14 h-14 rounded-2xl bg-orange-50 flex items-center justify-center mb-4">
              <TrendingUp className="w-7 h-7 text-orange-500" />
            </div>
            <p className="text-3xl font-black text-gray-900 mb-1">{formatCurrency(stats.today_revenue_cents)}</p>
            <p className="text-sm text-gray-500 font-medium">Today's Revenue</p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 mb-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {/* Search */}
          <div className="md:col-span-2">
            <div className="relative">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search by customer, email, or movie..."
                className="w-full pl-12 pr-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
              />
            </div>
          </div>

          {/* Status Filter */}
          <div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B] font-semibold"
            >
              <option value="ALL">All Status</option>
              <option value="CONFIRMED">Confirmed</option>
              <option value="PENDING">Pending</option>
              <option value="CANCELLED">Cancelled</option>
            </select>
          </div>

          {/* Date Filter */}
          <div>
            <select
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
              className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B] font-semibold"
            >
              <option value="ALL">All Time</option>
              <option value="TODAY">Today</option>
              <option value="WEEK">Last 7 Days</option>
              <option value="MONTH">Last 30 Days</option>
            </select>
          </div>
        </div>

        {/* Export Button */}
        <div className="mt-4 flex justify-end">
          <button className="px-6 py-2 bg-gray-100 text-gray-700 font-bold rounded-xl hover:bg-gray-200 transition-all flex items-center gap-2">
            <Download className="w-4 h-4" />
            Export CSV
          </button>
        </div>
      </div>

      {/* Bookings Table */}
      <div className="bg-white rounded-3xl border border-gray-100 shadow-sm overflow-hidden">
        {filteredBookings.length === 0 ? (
          <div className="p-12 text-center text-gray-400">
            <Users className="w-16 h-16 mx-auto mb-4 opacity-40" />
            <p className="font-bold text-lg mb-2">No bookings found</p>
            <p className="text-sm">Try adjusting your filters or search query</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Booking ID</th>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Customer</th>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Movie</th>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Theater</th>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Show Time</th>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Seats</th>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Amount</th>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Status</th>
                  <th className="px-6 py-4 text-left text-xs font-bold text-gray-700 uppercase">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {filteredBookings.map((booking) => (
                  <tr key={booking.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 text-sm font-mono text-gray-600">{booking.id.slice(0, 8)}</td>
                    <td className="px-6 py-4">
                      <p className="text-sm font-bold text-gray-900">{booking.user_name}</p>
                      <p className="text-xs text-gray-500">{booking.user_email}</p>
                    </td>
                    <td className="px-6 py-4 text-sm font-semibold text-gray-900">{booking.movie_title}</td>
                    <td className="px-6 py-4">
                      <p className="text-sm font-semibold text-gray-900">{booking.theater_name}</p>
                      <p className="text-xs text-gray-500">{booking.screen_name}</p>
                    </td>
                    <td className="px-6 py-4">
                      <p className="text-sm font-semibold text-gray-900">{formatDate(booking.show_time)}</p>
                      <p className="text-xs text-gray-500">{formatTime(booking.show_time)}</p>
                    </td>
                    <td className="px-6 py-4 text-sm font-semibold text-gray-900">{booking.seats.join(", ")}</td>
                    <td className="px-6 py-4 text-sm font-bold text-gray-900">{formatCurrency(booking.total_amount_cents)}</td>
                    <td className="px-6 py-4">
                      <span className={`px-3 py-1 rounded-lg text-xs font-bold ${getStatusColor(booking.status)}`}>
                        {booking.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-500">{formatDate(booking.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
