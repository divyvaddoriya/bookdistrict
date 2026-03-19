/**
 * Task 10.1: Create SeatSelectionPage main component
 * Requirements: 11.1-11.10, 12.1-12.6, 13.1-13.6
 */

import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { ChevronLeft, Calendar, Clock, MapPin } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { api } from "../../lib/api";
import {
  getSeatAvailability,
  lockSeats,
  unlockSeats,
  createBooking,
  type SeatWithStatus,
  type ShowSeatsResponse,
} from "../../lib/seats";
import { SeatGrid } from "../../components/SeatGrid";
import { BookingSummary } from "../../components/BookingSummary";

interface ShowDetail {
  id: string;
  movie_title: string;
  screen_name: string;
  multiplex_name: string;
  start_time: string;
  end_time: string;
}

export function SeatSelectionPage() {
  const { showId } = useParams<{ showId: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [show, setShow] = useState<ShowDetail | null>(null);
  const [seatData, setSeatData] = useState<ShowSeatsResponse | null>(null);
  const [selectedSeats, setSelectedSeats] = useState<Set<string>>(new Set());
  const [isLoading, setIsLoading] = useState(true);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState("");

  // Fetch show details and seat availability
  useEffect(() => {
    if (!user) {
      navigate("/login");
      return;
    }
    if (!showId) return;

    const fetchData = async () => {
      try {
        setIsLoading(true);

        // Fetch show details
        const { data: shows } = await api.get("/shows");
        const foundShow = shows.find((s: ShowDetail) => s.id === showId);
        if (!foundShow) {
          setError("Show not found");
          return;
        }
        setShow(foundShow);

        // Fetch seat availability
        const seats = await getSeatAvailability(showId);
        setSeatData(seats);

        // Initialize selected seats with user's locked seats
        const userLockedSeats = seats.seats
          .filter((seat) => seat.locked_by_current_user)
          .map((seat) => seat.seat_id);
        setSelectedSeats(new Set(userLockedSeats));
      } catch (err: any) {
        setError(err.message || "Failed to load seat information");
      } finally {
        setIsLoading(false);
      }
    };

    fetchData();
  }, [showId, user, navigate]);

  // Handle seat selection/deselection
  const handleSeatClick = async (seat: SeatWithStatus) => {
    if (isProcessing) return;

    // Can't interact with booked seats or seats locked by others
    if (seat.status === "BOOKED" || (seat.status === "LOCKED" && !seat.locked_by_current_user)) {
      return;
    }

    setIsProcessing(true);
    setError("");

    try {
      const isSelected = selectedSeats.has(seat.seat_id);

      if (isSelected) {
        // Unlock seat
        await unlockSeats(showId!, [seat.seat_id]);
        setSelectedSeats((prev) => {
          const next = new Set(prev);
          next.delete(seat.seat_id);
          return next;
        });

        // Update seat status in local state
        setSeatData((prev) => {
          if (!prev) return prev;
          return {
            ...prev,
            seats: prev.seats.map((s) =>
              s.seat_id === seat.seat_id
                ? { ...s, status: "AVAILABLE", locked_by_current_user: false }
                : s
            ),
          };
        });
      } else {
        // Lock seat
        await lockSeats(showId!, [seat.seat_id]);
        setSelectedSeats((prev) => new Set(prev).add(seat.seat_id));

        // Update seat status in local state
        setSeatData((prev) => {
          if (!prev) return prev;
          return {
            ...prev,
            seats: prev.seats.map((s) =>
              s.seat_id === seat.seat_id
                ? { ...s, status: "LOCKED", locked_by_current_user: true }
                : s
            ),
          };
        });
      }
    } catch (err: any) {
      setError(err.message || "Failed to update seat selection");
      // Refresh seat data on error
      try {
        const seats = await getSeatAvailability(showId!);
        setSeatData(seats);
        const userLockedSeats = seats.seats
          .filter((seat) => seat.locked_by_current_user)
          .map((seat) => seat.seat_id);
        setSelectedSeats(new Set(userLockedSeats));
      } catch {
        // Ignore refresh errors
      }
    } finally {
      setIsProcessing(false);
    }
  };

  // Handle proceed to checkout
  const handleProceedToCheckout = async () => {
    if (!seatData || selectedSeats.size === 0) return;

    setIsProcessing(true);
    setError("");

    try {
      // Get seat_show_ids for selected seats
      const seatShowIds = seatData.seats
        .filter((seat) => selectedSeats.has(seat.seat_id))
        .map((seat) => seat.id);

      // Create booking
      const booking = await createBooking(showId!, seatShowIds);
      
      // Navigate to checkout/payment page
      navigate(`/checkout/${booking.booking_id}`);
    } catch (err: any) {
      setError(err.message || "Failed to create booking");
    } finally {
      setIsProcessing(false);
    }
  };

  // Format date and time helpers
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString("en-US", {
      weekday: "short",
      month: "short",
      day: "numeric",
    });
  };

  const formatTime = (dateString: string) => {
    return new Date(dateString).toLocaleTimeString("en-US", {
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // Calculate total price
  const totalPrice = seatData
    ? seatData.seats
        .filter((seat) => selectedSeats.has(seat.seat_id))
        .reduce((sum, seat) => sum + seat.price_cents, 0)
    : 0;

  if (isLoading || !show || !seatData) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-white text-lg font-semibold">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-white">
      {/* Header */}
      <div className="border-b border-gray-700/50 bg-gray-900/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-2 text-gray-400 hover:text-white transition-colors"
          >
            <ChevronLeft className="w-5 h-5" />
            <span className="font-semibold">Back</span>
          </button>
          <div className="text-center">
            <h1 className="text-xl font-black text-white">{show.movie_title}</h1>
            <p className="text-xs text-gray-400 mt-0.5">
              {show.multiplex_name} · {show.screen_name}
            </p>
          </div>
          <div className="w-20" />
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left: Show Info & Booking Summary */}
          <div className="lg:col-span-1 space-y-6">
            {/* Show Info Card */}
            <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl border border-gray-700/50 p-6">
              <div className="aspect-[2/3] bg-gradient-to-br from-blue-500/20 to-purple-500/20 rounded-2xl mb-4 flex items-center justify-center">
                <div className="text-6xl">🎬</div>
              </div>
              <h2 className="text-2xl font-black text-white mb-3">{show.movie_title}</h2>

              <div className="space-y-2 text-sm">
                <div className="flex items-center gap-2 text-gray-400">
                  <Calendar className="w-4 h-4" />
                  <span>{formatDate(show.start_time)}</span>
                </div>
                <div className="flex items-center gap-2 text-gray-400">
                  <Clock className="w-4 h-4" />
                  <span>{formatTime(show.start_time)}</span>
                </div>
                <div className="flex items-center gap-2 text-gray-400">
                  <MapPin className="w-4 h-4" />
                  <span>{show.multiplex_name}</span>
                </div>
              </div>
            </div>

            {/* Booking Summary */}
            <BookingSummary
              selectedSeats={seatData.seats.filter((seat) =>
                selectedSeats.has(seat.seat_id)
              )}
              totalPrice={totalPrice}
              onRemoveSeat={(seatId: string) => {
                const seat = seatData.seats.find((s) => s.seat_id === seatId);
                if (seat) handleSeatClick(seat);
              }}
              onProceedToCheckout={handleProceedToCheckout}
              isProcessing={isProcessing}
            />
          </div>

          {/* Right: Seat Grid */}
          <div className="lg:col-span-2">
            <SeatGrid
              seats={seatData.seats}
              selectedSeats={selectedSeats}
              onSeatClick={handleSeatClick}
              isProcessing={isProcessing}
            />
          </div>
        </div>
      </div>

      {/* Error Toast */}
      {error && (
        <div className="fixed bottom-6 right-6 bg-red-500 text-white px-6 py-4 rounded-2xl shadow-2xl shadow-red-500/50 animate-slide-up z-50">
          <p className="font-semibold">{error}</p>
        </div>
      )}
    </div>
  );
}
