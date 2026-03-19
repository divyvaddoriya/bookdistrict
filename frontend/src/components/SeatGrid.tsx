/**
 * Task 10.2: Implement SeatGrid and Seat components
 * Requirements: 11.1-11.10, 23.1-23.5
 */

import type { SeatWithStatus } from "../lib/seats";
import { Seat } from "./Seat";

export interface SeatGridProps {
  seats: SeatWithStatus[];
  selectedSeats: Set<string>;
  onSeatClick: (seat: SeatWithStatus) => void;
  isProcessing: boolean;
}

export function SeatGrid({ seats, selectedSeats, onSeatClick, isProcessing }: SeatGridProps) {
  // Organize seats by row and column
  const seatsByRow = seats.reduce((acc, seat) => {
    if (!acc[seat.row_label]) {
      acc[seat.row_label] = [];
    }
    acc[seat.row_label].push(seat);
    return acc;
  }, {} as Record<string, SeatWithStatus[]>);

  // Sort rows alphabetically
  const rows = Object.keys(seatsByRow).sort();

  // Get max columns for layout. Guard empty state to avoid invalid array lengths.
  const maxColumns = rows.length
    ? Math.max(
        ...Object.values(seatsByRow).map((rowSeats) =>
          Math.max(...rowSeats.map((s) => s.column_number))
        )
      )
    : 0;

  return (
    <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl border border-gray-700/50 p-8">
      {/* Screen Indicator */}
      <div className="mb-12">
        <div className="relative">
          <div className="h-2 bg-gradient-to-r from-transparent via-blue-400 to-transparent rounded-full mb-3 shadow-lg shadow-blue-500/50" />
          <p className="text-center text-xs text-gray-400 font-bold tracking-[0.3em] uppercase">
            Screen
          </p>
        </div>
      </div>

      {/* Seat Matrix */}
      {rows.length === 0 ? (
        <div className="mb-12 rounded-2xl border border-gray-700/50 bg-gray-900/40 p-8 text-center">
          <p className="text-lg font-semibold text-white">No seats available for this show</p>
          <p className="mt-2 text-sm text-gray-400">
            Ask the multiplex owner to configure seats and recreate/reschedule the show.
          </p>
        </div>
      ) : (
        <div className="space-y-3 mb-12">
          {rows.map((row) => {
          const rowSeats = seatsByRow[row].sort((a, b) => a.column_number - b.column_number);

          return (
            <div key={row} className="flex items-center justify-center gap-2">
              {/* Row Label (Left) */}
              <span className="w-8 text-center text-sm font-bold text-gray-500">{row}</span>

              {/* Seats */}
              <div className="flex gap-2">
                {Array.from({ length: maxColumns }, (_, colIndex) => {
                  const col = colIndex + 1;
                  const seat = rowSeats.find((s) => s.column_number === col);

                  // Add aisle spacing after columns 4 and 12 for better layout
                  const needsAisle = col === 4 || col === 12;

                  return (
                    <div key={col} className="flex gap-2">
                      {seat ? (
                        <Seat
                          seat={seat}
                          isSelected={selectedSeats.has(seat.seat_id)}
                          onClick={() => onSeatClick(seat)}
                          disabled={isProcessing}
                        />
                      ) : (
                        <div className="w-10 h-10" /> // Empty space for missing seats
                      )}
                      {needsAisle && col < maxColumns && <div className="w-4" />}
                    </div>
                  );
                })}
              </div>

              {/* Row Label (Right) */}
              <span className="w-8 text-center text-sm font-bold text-gray-500">{row}</span>
            </div>
          );
          })}
        </div>
      )}

      {/* Legend */}
      <div className="flex flex-wrap gap-6 justify-center text-sm">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gray-700/50 border border-gray-600/50" />
          <span className="text-gray-400">Available</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-blue-600 shadow-lg shadow-blue-500/50" />
          <span className="text-gray-400">Selected</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-yellow-500/20 border border-yellow-500/30" />
          <span className="text-gray-400">Locked</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gray-700" />
          <span className="text-gray-400">Booked</span>
        </div>
      </div>
    </div>
  );
}
