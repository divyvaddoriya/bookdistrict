/**
 * Task 10.3: Create seat visual states and styling
 * Requirements: 12.1-12.6, 23.1-23.5, 24.1-24.5
 */

import type { SeatWithStatus } from "../lib/seats";

export interface SeatProps {
  seat: SeatWithStatus;
  isSelected: boolean;
  onClick: () => void;
  disabled: boolean;
}

export function Seat({ seat, isSelected, onClick, disabled }: SeatProps) {
  const isBooked = seat.status === "BOOKED";
  const isLockedByOther = seat.status === "LOCKED" && !seat.locked_by_current_user;
  const isAvailable = seat.status === "AVAILABLE";
  const isInteractive = (isAvailable || isSelected) && !disabled;

  // Determine seat styling based on status
  const getSeatClassName = () => {
    const baseClasses = "w-10 h-10 rounded-lg text-xs font-bold transition-all relative group";
    
    if (isBooked) {
      return `${baseClasses} bg-gray-700 text-gray-500 cursor-not-allowed`;
    }
    
    if (isSelected) {
      return `${baseClasses} bg-gradient-to-br from-blue-500 to-blue-600 text-white shadow-lg shadow-blue-500/50 scale-110 cursor-pointer`;
    }
    
    if (isLockedByOther) {
      return `${baseClasses} bg-yellow-500/20 text-yellow-400 cursor-not-allowed border border-yellow-500/30`;
    }
    
    // Available
    return `${baseClasses} bg-gray-700/50 text-gray-400 hover:bg-blue-500/30 hover:text-blue-300 hover:scale-105 border border-gray-600/50 cursor-pointer`;
  };

  // Get seat type badge color
  const getSeatTypeBadge = () => {
    switch (seat.seat_type) {
      case "PREMIUM":
        return "bg-purple-500/20 text-purple-300";
      case "VIP":
        return "bg-amber-500/20 text-amber-300";
      default:
        return "";
    }
  };

  return (
    <button
      onClick={onClick}
      disabled={!isInteractive}
      className={getSeatClassName()}
      aria-label={`Seat ${seat.seat_identifier}, ${seat.seat_type}, ${seat.status}`}
      aria-pressed={isSelected}
    >
      {seat.column_number}
      
      {/* Seat type indicator for premium/VIP seats */}
      {seat.seat_type !== "REGULAR" && (
        <div className={`absolute -top-1 -right-1 w-2 h-2 rounded-full ${getSeatTypeBadge()}`} />
      )}
      
      {/* Tooltip */}
      <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-3 py-2 bg-gray-900 text-white text-xs rounded-lg opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-10 shadow-xl">
        <div className="font-bold">{seat.seat_identifier}</div>
        <div className="text-gray-400">{seat.seat_type}</div>
        <div className="text-blue-400">₹{(seat.price_cents / 100).toFixed(0)}</div>
        {isBooked && <div className="text-red-400">Booked</div>}
        {isLockedByOther && <div className="text-yellow-400">Locked by another user</div>}
      </div>
    </button>
  );
}
