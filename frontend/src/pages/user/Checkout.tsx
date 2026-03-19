import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api } from "../../lib/api";
import { CheckCircle2, Ticket, ChevronLeft } from "lucide-react";

interface Booking {
  id: string;
  show_id: string;
  status: string;
  total_amount_cents: number;
  created_at: string;
}

export function Checkout() {
  const { bookingId } = useParams<{ bookingId: string }>();
  const navigate = useNavigate();
  const [booking, setBooking] = useState<Booking | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isConfirming, setIsConfirming] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!bookingId) {
      setIsLoading(false);
      return;
    }

    api
      .get(`/api/bookings/${bookingId}`)
      .then(({ data }) => {
        setBooking(data as Booking);
      })
      .catch(() => {
        setBooking(null);
      })
      .finally(() => setIsLoading(false));
  }, [bookingId]);

  const handleConfirm = async () => {
    if (!booking) return;
    setIsConfirming(true); setError("");
    try {
      await api.post(`/api/bookings/${booking.id}/confirm`, { payment_reference: `MOCK-${Date.now()}` });
      setConfirmed(true);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Payment failed. Please try again.");
    } finally {
      setIsConfirming(false);
    }
  };

  if (isLoading) return <div className="flex items-center justify-center h-64 text-gray-400">Loading...</div>;
  if (!booking) return <div className="text-center py-12 text-gray-500">Booking not found.</div>;

  if (confirmed) {
    return (
      <div className="max-w-md mx-auto text-center py-12">
        <div className="bg-white rounded-3xl border border-gray-100 shadow-xl p-10">
          <div className="w-20 h-20 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-6">
            <CheckCircle2 className="w-10 h-10 text-green-500" />
          </div>
          <h1 className="text-2xl font-black text-gray-900 mb-2">Booking Confirmed!</h1>
          <p className="text-gray-500 text-sm mb-6">Your tickets have been booked successfully.</p>
          <div className="bg-gray-50 rounded-2xl p-4 mb-6 text-left">
            <p className="text-xs text-gray-400 font-semibold mb-1">BOOKING ID</p>
            <p className="font-mono text-sm text-gray-700">{booking.id}</p>
            <p className="text-xs text-gray-400 font-semibold mt-3 mb-1">AMOUNT PAID</p>
            <p className="font-bold text-primary text-lg">₹{(booking.total_amount_cents / 100).toFixed(0)}</p>
          </div>
          <div className="space-y-3">
            <button onClick={() => navigate("/tickets")}
              className="w-full py-3 bg-primary text-white font-bold rounded-xl hover:bg-primary-light transition-all shadow-md shadow-primary/20">
              View My Tickets
            </button>
            <button onClick={() => navigate("/movies")}
              className="w-full py-3 bg-gray-50 text-gray-700 font-bold rounded-xl hover:bg-gray-100 transition-all border border-gray-200">
              Browse More Movies
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-lg mx-auto">
      <button onClick={() => navigate(-1)} className="flex items-center gap-1 text-primary font-semibold text-sm mb-6 hover:underline">
        <ChevronLeft className="w-4 h-4" /> Back
      </button>

      <h1 className="text-2xl font-black text-gray-900 mb-6">Checkout</h1>

      <div className="bg-white rounded-2xl border border-gray-100 shadow-sm p-6 mb-6">
        <h2 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
          <Ticket className="w-4 h-4 text-primary" /> Order Summary
        </h2>
        <div className="space-y-3 text-sm">
          <div className="flex justify-between text-gray-600">
            <span>Booking ID</span>
            <span className="font-mono text-gray-500 text-xs">{booking.id.slice(0, 8)}...</span>
          </div>
          <div className="flex justify-between text-gray-600">
            <span>Status</span>
            <span className="bg-yellow-100 text-yellow-700 text-xs font-bold px-2 py-0.5 rounded-md">{booking.status}</span>
          </div>
          <div className="border-t border-gray-100 pt-3 flex justify-between font-black text-gray-900 text-base">
            <span>Total</span>
            <span className="text-primary">₹{(booking.total_amount_cents / 100).toFixed(0)}</span>
          </div>
        </div>
      </div>

      {/* Payment mock */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-sm p-6 mb-6">
        <h2 className="font-bold text-gray-900 mb-4">Payment</h2>
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 flex items-center gap-3 text-sm text-green-700">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>Demo mode — click "Pay Now" to confirm the booking without a real payment.</span>
        </div>
      </div>

      {error && <div className="p-3 mb-4 bg-red-50 text-red-700 text-sm rounded-xl border border-red-200">{error}</div>}

      <button
        onClick={handleConfirm}
        disabled={isConfirming}
        className="w-full py-4 bg-primary text-white font-black rounded-2xl hover:bg-primary-light transition-all shadow-lg shadow-primary/30 active:scale-95 disabled:opacity-50 text-lg">
        {isConfirming ? "Processing..." : `Pay ₹${(booking.total_amount_cents / 100).toFixed(0)}`}
      </button>
    </div>
  );
}
