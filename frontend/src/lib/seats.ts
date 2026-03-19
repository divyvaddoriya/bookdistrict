/**
 * API client methods for seat operations
 * Task 12.1: Create API client methods for seat operations
 */

import { api } from "./api";

// ============================================================================
// TYPE DEFINITIONS
// ============================================================================

export type SeatType = "REGULAR" | "PREMIUM" | "VIP";

export type SeatStatus = "AVAILABLE" | "LOCKED" | "BOOKED";

export type BookingStatus = "PENDING" | "CONFIRMED" | "CANCELLED";

export interface SeatWithStatus {
  id: string; // seat_show_id
  seat_id: string;
  row_label: string;
  column_number: number;
  seat_type: SeatType;
  seat_identifier: string;
  status: SeatStatus;
  price_cents: number;
  locked_by_current_user: boolean;
}

export interface AvailabilitySummary {
  total_seats: number;
  available: number;
  locked: number;
  booked: number;
}

export interface ShowSeatsResponse {
  show_id: string;
  screen_id: string;
  seats: SeatWithStatus[];
  summary: AvailabilitySummary;
}

export interface LockedSeatInfo {
  seat_show_id: string;
  seat_identifier: string;
  lock_expires_at: string;
}

export interface LockSeatsResponse {
  locked_seats: LockedSeatInfo[];
  lock_duration_seconds: number;
}

export interface UnlockSeatsResponse {
  unlocked_seats: string[];
  message: string;
}

export interface BookedSeatInfo {
  seat_identifier: string;
  seat_type: SeatType;
  price_cents: number;
}

export interface CreateBookingResponse {
  booking_id: string;
  show_id: string;
  status: BookingStatus;
  seats: BookedSeatInfo[];
  total_amount_cents: number;
  payment_required: boolean;
  payment_deadline: string | null;
  created_at: string;
}

export interface ConfirmBookingResponse {
  booking_id: string;
  status: BookingStatus;
  confirmation_code: string;
  seats: string[];
  total_amount_cents: number;
  confirmed_at: string;
}

// ============================================================================
// API CLIENT METHODS
// ============================================================================

/**
 * Get seat availability for a show
 * Requirements: 9.1-9.5
 */
export async function getSeatAvailability(showId: string): Promise<ShowSeatsResponse> {
  try {
    const { data } = await api.get<ShowSeatsResponse>(`/api/shows/${showId}/seats`);
    return data;
  } catch (error: any) {
    throw new Error(
      error.response?.data?.detail || 
      error.response?.data?.error || 
      "Failed to fetch seat availability"
    );
  }
}

/**
 * Lock seats for booking
 * Requirements: 3.1-3.6, 16.1-16.4
 */
export async function lockSeats(
  showId: string,
  seatIds: string[]
): Promise<LockSeatsResponse> {
  try {
    const { data } = await api.post<LockSeatsResponse>(
      `/api/shows/${showId}/seats/lock`,
      { seat_ids: seatIds }
    );
    return data;
  } catch (error: any) {
    // Handle specific error cases
    if (error.response?.status === 409) {
      const unavailableSeats = error.response?.data?.unavailable_seats || [];
      throw new Error(
        unavailableSeats.length > 0
          ? `Seats not available: ${unavailableSeats.join(", ")}`
          : "One or more seats are not available"
      );
    }
    if (error.response?.status === 429) {
      throw new Error("Too many requests. Please wait a moment and try again.");
    }
    throw new Error(
      error.response?.data?.detail || 
      error.response?.data?.error || 
      "Failed to lock seats"
    );
  }
}

/**
 * Unlock previously locked seats
 * Requirements: 3.1-3.6
 */
export async function unlockSeats(
  showId: string,
  seatIds: string[]
): Promise<UnlockSeatsResponse> {
  try {
    const { data } = await api.post<UnlockSeatsResponse>(
      `/api/shows/${showId}/seats/unlock`,
      { seat_ids: seatIds }
    );
    return data;
  } catch (error: any) {
    throw new Error(
      error.response?.data?.detail || 
      error.response?.data?.error || 
      "Failed to unlock seats"
    );
  }
}

/**
 * Create a booking from locked seats
 * Requirements: 5.1-5.8
 */
export async function createBooking(
  showId: string,
  seatShowIds: string[],
  paymentMethod: string = "CARD"
): Promise<CreateBookingResponse> {
  try {
    const { data } = await api.post<CreateBookingResponse>("/api/bookings", {
      show_id: showId,
      seat_show_ids: seatShowIds,
      payment_method: paymentMethod,
    });
    return data;
  } catch (error: any) {
    // Handle specific error cases
    if (error.response?.status === 400) {
      throw new Error(
        error.response?.data?.details || 
        "Invalid seat selection. Please ensure all seats are locked by you."
      );
    }
    if (error.response?.status === 409) {
      throw new Error("Seats are no longer available. Please select different seats.");
    }
    throw new Error(
      error.response?.data?.detail || 
      error.response?.data?.error || 
      "Failed to create booking"
    );
  }
}

/**
 * Confirm booking after payment
 * Requirements: 5.1-5.8
 */
export async function confirmBooking(
  bookingId: string,
  paymentReference: string
): Promise<ConfirmBookingResponse> {
  try {
    const { data } = await api.post<ConfirmBookingResponse>(
      `/api/bookings/${bookingId}/confirm`,
      { payment_reference: paymentReference }
    );
    return data;
  } catch (error: any) {
    throw new Error(
      error.response?.data?.detail || 
      error.response?.data?.error || 
      "Failed to confirm booking"
    );
  }
}

/**
 * Get user's locked seats for a show
 * Requirements: 9.1-9.5
 */
export async function getMyLockedSeats(showId: string) {
  try {
    const { data } = await api.get(`/api/shows/${showId}/my-locks`);
    return data;
  } catch (error: any) {
    throw new Error(
      error.response?.data?.detail || 
      error.response?.data?.error || 
      "Failed to fetch locked seats"
    );
  }
}
