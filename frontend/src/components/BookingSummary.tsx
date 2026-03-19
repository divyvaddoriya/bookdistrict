/**
 * Task 10.4: Implement BookingSummary panel
 * Requirements: 13.1-13.6
 */

import { X } from "lucide-react";
import type { SeatWithStatus } from "../lib/seats";

export interface BookingSummaryProps {
  selectedSeats: SeatWithStatus[];
  totalPrice: number;
  onRemoveSeat: (seatId: string) => void;
  onProceedToCheckout: () => void;
  isProcessing: boolean;
}

export function BookingSummary({
  selectedSeats,
  totalPrice,
  onRemoveSeat,
  onProceedToCheckout,
  isProcessing,
}: BookingSummaryProps) {
  // Group seats by type for price breakdown
  const seatsByType = selectedSeats.reduce((acc, seat) => {
    if (!acc[seat.seat_type]) {
      acc[seat.seat_type] = { count: 0, total: 0 };
    }
    acc[seat.seat_type].count += 1;
    acc[seat.seat_type].total += seat.price_cents;
    return acc;
  }, {} as Record<string, { count: number; total: number }>);

  return (
    <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl border border-gray-700/50 p-6">
      <h3 className="text-lg font-black text-white mb-4">Selected Seats</h3>

      {selectedSeats.length === 0 ? (
        <p className="text-gray-400 text-sm text-center py-8">No seats selected</p>
      ) : (
        <>
          {/* Selected Seats List */}
          <div className="space-y-2 mb-6">
            {selectedSeats.map((seat) => (
              <div
                key={seat.seat_id}
                className="flex items-center justify-between bg-gray-700/50 rounded-xl p-3"
              >
                <div>
                  <p className="font-bold text-white">
                    {seat.seat_identifier}
                    {seat.seat_type !== "REGULAR" && (
                      <span className="ml-2 text-xs px-2 py-0.5 rounded-full bg-purple-500/20 text-purple-300">
                        {seat.seat_type}
                      </span>
                    )}
                  </p>
                  <p className="text-xs text-gray-400">
                    ₹{(seat.price_cents / 100).toFixed(0)}
                  </p>
                </div>
                <button
                  onClick={() => onRemoveSeat(seat.seat_id)}
                  disabled={isProcessing}
                  className="w-8 h-8 rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors flex items-center justify-center disabled:opacity-50"
                  aria-label={`Remove seat ${seat.seat_identifier}`}
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>

          {/* Price Breakdown */}
          <div className="space-y-2 mb-6 pb-6 border-b border-gray-700/50">
            {Object.entries(seatsByType).map(([type, { count, total }]) => (
              <div key={type} className="flex items-center justify-between text-sm">
                <span className="text-gray-400">
                  {type} × {count}
                </span>
                <span className="text-white font-semibold">
                  ₹{(total / 100).toFixed(0)}
                </span>
              </div>
            ))}
          </div>

          {/* Total */}
          <div className="flex items-center justify-between mb-4">
            <span className="text-gray-400 font-semibold">Total</span>
            <span className="text-3xl font-black text-white">
              ₹{(totalPrice / 100).toFixed(0)}
            </span>
          </div>

          {/* Checkout Button */}
          <button
            onClick={onProceedToCheckout}
            disabled={selectedSeats.length === 0 || isProcessing}
            className="w-full py-4 bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white font-bold rounded-2xl transition-all shadow-lg shadow-blue-500/30 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isProcessing ? "Processing..." : "Continue to Payment"}
          </button>

          {/* Info Text */}
          <p className="text-xs text-gray-500 text-center mt-3">
            Seats will be held for 5 minutes
          </p>
        </>
      )}
    </div>
  );
}
