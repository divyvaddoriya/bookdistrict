/**
 * Task 13.1: Create SeatConfigurationPage for multiplex owners
 * Requirements: 14.1-14.7
 */

import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { ChevronLeft, Grid, DollarSign, Save, Trash2 } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { api } from "../../lib/api";

interface Seat {
  id: string;
  row_label: string;
  column_number: number;
  seat_type: "REGULAR" | "PREMIUM" | "VIP";
  seat_identifier: string;
}

interface Screen {
  id: string;
  name: string;
  multiplex_id: string;
  multiplex_name: string;
}

interface PricingConfig {
  seat_type: "REGULAR" | "PREMIUM" | "VIP";
  price_cents: number;
}

export function SeatConfigurationPage() {
  const { screenId } = useParams<{ screenId: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [screen, setScreen] = useState<Screen | null>(null);
  const [seats, setSeats] = useState<Seat[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // Generation form state
  const [rowLabels, setRowLabels] = useState("A,B,C,D,E,F,G,H");
  const [columnCount, setColumnCount] = useState(12);
  const [defaultSeatType, setDefaultSeatType] = useState<"REGULAR" | "PREMIUM" | "VIP">("REGULAR");

  // Pricing form state
  const [pricing, setPricing] = useState<PricingConfig[]>([
    { seat_type: "REGULAR", price_cents: 20000 },
    { seat_type: "PREMIUM", price_cents: 30000 },
    { seat_type: "VIP", price_cents: 50000 },
  ]);

  // Fetch screen and seats
  useEffect(() => {
    if (!user || user.role !== "MULTIPLEX_OWNER") {
      navigate("/");
      return;
    }
    if (!screenId) return;

    const fetchData = async () => {
      try {
        setIsLoading(true);

        // Fetch all multiplexes first
        const { data: multiplexes } = await api.get("/multiplex");
        
        // Find the screen by checking each multiplex
        let foundScreen: Screen | null = null;
        for (const mx of multiplexes) {
          try {
            const { data: screens } = await api.get(`/multiplex/${mx.id}/screens`);
            const screen = screens.find((s: Screen) => s.id === screenId);
            if (screen) {
              foundScreen = {
                ...screen,
                multiplex_name: mx.name,
              };
              break;
            }
          } catch (err) {
            // Continue to next multiplex
            continue;
          }
        }
        
        if (!foundScreen) {
          setError("Screen not found");
          return;
        }
        setScreen(foundScreen);

        // Fetch existing seats
        try {
          const { data } = await api.get(`/api/screens/${screenId}/seats`);
          setSeats(data.seats || []);
        } catch (err: any) {
          // No seats yet, that's okay
          if (err.response?.status !== 404) {
            console.error("Failed to fetch seats:", err);
          }
        }
      } catch (err: any) {
        setError(err.message || "Failed to load screen information");
      } finally {
        setIsLoading(false);
      }
    };

    fetchData();
  }, [screenId, user, navigate]);

  // Delete all seats
  const handleDeleteAllSeats = async () => {
    if (!confirm("Are you sure you want to delete ALL seats? This cannot be undone.")) return;

    setIsSaving(true);
    setError("");
    setSuccess("");

    try {
      await api.delete(`/api/screens/${screenId}/seats`);

      setSeats([]);
      setSuccess("Seating arrangement cleared successfully!");
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || "Failed to delete seats");
    } finally {
      setIsSaving(false);
    }
  };

  // Generate seats
  const handleGenerateSeats = async () => {
    if (!screenId) return;

    setIsSaving(true);
    setError("");
    setSuccess("");

    try {
      const rowLabelsArray = rowLabels.split(",").map((r) => r.trim()).filter(Boolean);

      const { data } = await api.post(`/api/screens/${screenId}/seats/generate`, {
        row_labels: rowLabelsArray,
        column_count: columnCount,
        default_seat_type: defaultSeatType,
      });

      setSuccess(`Generated ${data.seats_created} seats successfully!`);

      // Refresh seats
      const { data: seatsData } = await api.get(`/api/screens/${screenId}/seats`);
      setSeats(seatsData.seats || []);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || "Failed to generate seats");
    } finally {
      setIsSaving(false);
    }
  };

  // Update seat type
  const handleUpdateSeatType = async (seatId: string, newType: "REGULAR" | "PREMIUM" | "VIP") => {
    setError("");
    setSuccess("");

    try {
      await api.patch(`/api/seats/${seatId}`, {
        seat_type: newType,
      });

      // Update local state
      setSeats((prev) =>
        prev.map((seat) => (seat.id === seatId ? { ...seat, seat_type: newType } : seat))
      );

      setSuccess("Seat type updated successfully!");
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || "Failed to update seat type");
    }
  };

  // Delete seat
  const handleDeleteSeat = async (seatId: string) => {
    if (!confirm("Are you sure you want to delete this seat?")) return;

    setError("");
    setSuccess("");

    try {
      await api.delete(`/api/seats/${seatId}`);

      // Update local state
      setSeats((prev) => prev.filter((seat) => seat.id !== seatId));

      setSuccess("Seat deleted successfully!");
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || "Failed to delete seat");
    }
  };

  // Delete all seats in a specific row
  const handleDeleteRow = async (rowLabel: string) => {
    const rowSeats = seats.filter((seat) => seat.row_label === rowLabel);
    if (rowSeats.length === 0) return;
    if (!confirm(`Delete all seats in row ${rowLabel}?`)) return;

    setIsSaving(true);
    setError("");
    setSuccess("");

    try {
      await Promise.all(rowSeats.map((seat) => api.delete(`/api/seats/${seat.id}`)));
      setSeats((prev) => prev.filter((seat) => seat.row_label !== rowLabel));
      setSuccess(`Row ${rowLabel} deleted successfully!`);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || `Failed to delete row ${rowLabel}`);
    } finally {
      setIsSaving(false);
    }
  };

  // Save pricing
  const handleSavePricing = async () => {
    if (!screenId) return;

    setIsSaving(true);
    setError("");
    setSuccess("");

    try {
      await api.post(`/api/screens/${screenId}/pricing`, {
        pricing: pricing,
      });

      setSuccess("Pricing updated successfully!");
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || "Failed to update pricing");
    } finally {
      setIsSaving(false);
    }
  };

  // Organize seats by row
  const seatsByRow = seats.reduce((acc, seat) => {
    if (!acc[seat.row_label]) {
      acc[seat.row_label] = [];
    }
    acc[seat.row_label].push(seat);
    return acc;
  }, {} as Record<string, Seat[]>);

  const rows = Object.keys(seatsByRow).sort();

  if (isLoading || !screen) {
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
            <h1 className="text-xl font-black text-white">Seat Configuration</h1>
            <p className="text-xs text-gray-400 mt-0.5">
              {screen.multiplex_name} · {screen.name}
            </p>
          </div>
          <div className="w-20" />
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left: Configuration Forms */}
          <div className="lg:col-span-1 space-y-6">
            {/* Delete All Seats (if seats exist) */}
            {seats.length > 0 && (
              <div className="bg-red-900/20 backdrop-blur-sm rounded-3xl border border-red-700/50 p-6">
                <div className="flex items-center gap-3 mb-4">
                  <Trash2 className="w-5 h-5 text-red-400" />
                  <h2 className="text-lg font-black text-white">Reset Configuration</h2>
                </div>

                <p className="text-sm text-gray-400 mb-4">
                  Delete all seats to reconfigure the layout. This will only work if no shows are scheduled.
                </p>

                <button
                  onClick={handleDeleteAllSeats}
                  disabled={isSaving}
                  className="w-full py-3 bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white font-bold rounded-xl transition-all shadow-lg shadow-red-500/30 disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  <Trash2 className="w-4 h-4" />
                  {isSaving ? "Clearing..." : "Clear Seating Arrangement"}
                </button>
              </div>
            )}

            {/* Generate Seats Form */}
            {seats.length === 0 && (
              <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl border border-gray-700/50 p-6">
                <div className="flex items-center gap-3 mb-4">
                  <Grid className="w-5 h-5 text-blue-400" />
                  <h2 className="text-lg font-black text-white">Generate Seats</h2>
                </div>

                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-semibold text-gray-400 mb-2">
                      Row Labels (comma-separated)
                    </label>
                    <input
                      type="text"
                      value={rowLabels}
                      onChange={(e) => setRowLabels(e.target.value)}
                      className="w-full px-4 py-3 bg-gray-700/50 border border-gray-600/50 rounded-xl text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                      placeholder="A,B,C,D,E"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-semibold text-gray-400 mb-2">
                      Columns per Row
                    </label>
                    <input
                      type="number"
                      value={columnCount}
                      onChange={(e) => setColumnCount(parseInt(e.target.value) || 0)}
                      min={1}
                      max={50}
                      className="w-full px-4 py-3 bg-gray-700/50 border border-gray-600/50 rounded-xl text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-semibold text-gray-400 mb-2">
                      Default Seat Type
                    </label>
                    <select
                      value={defaultSeatType}
                      onChange={(e) => setDefaultSeatType(e.target.value as any)}
                      className="w-full px-4 py-3 bg-gray-700/50 border border-gray-600/50 rounded-xl text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="REGULAR">Regular</option>
                      <option value="PREMIUM">Premium</option>
                      <option value="VIP">VIP</option>
                    </select>
                  </div>

                  <button
                    onClick={handleGenerateSeats}
                    disabled={isSaving}
                    className="w-full py-3 bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white font-bold rounded-xl transition-all shadow-lg shadow-blue-500/30 disabled:opacity-50"
                  >
                    {isSaving ? "Generating..." : "Generate Seats"}
                  </button>
                </div>
              </div>
            )}

            {/* Pricing Configuration */}
            <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl border border-gray-700/50 p-6">
              <div className="flex items-center gap-3 mb-4">
                <DollarSign className="w-5 h-5 text-green-400" />
                <h2 className="text-lg font-black text-white">Pricing</h2>
              </div>

              <div className="space-y-4">
                {pricing.map((config, index) => (
                  <div key={config.seat_type}>
                    <label className="block text-sm font-semibold text-gray-400 mb-2">
                      {config.seat_type} (₹)
                    </label>
                    <input
                      type="number"
                      value={config.price_cents / 100}
                      onChange={(e) => {
                        const newPricing = [...pricing];
                        newPricing[index].price_cents = parseInt(e.target.value) * 100 || 0;
                        setPricing(newPricing);
                      }}
                      min={0}
                      className="w-full px-4 py-3 bg-gray-700/50 border border-gray-600/50 rounded-xl text-white focus:outline-none focus:ring-2 focus:ring-green-500"
                    />
                  </div>
                ))}

                <button
                  onClick={handleSavePricing}
                  disabled={isSaving}
                  className="w-full py-3 bg-gradient-to-r from-green-500 to-green-600 hover:from-green-600 hover:to-green-700 text-white font-bold rounded-xl transition-all shadow-lg shadow-green-500/30 disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  <Save className="w-4 h-4" />
                  {isSaving ? "Saving..." : "Save Pricing"}
                </button>
              </div>
            </div>
          </div>

          {/* Right: Seat Grid Preview */}
          <div className="lg:col-span-2">
            <div className="bg-gray-800/50 backdrop-blur-sm rounded-3xl border border-gray-700/50 p-8">
              {seats.length === 0 ? (
                <div className="text-center py-16">
                  <Grid className="w-16 h-16 text-gray-600 mx-auto mb-4" />
                  <p className="text-gray-400 text-lg font-semibold">No seats configured yet</p>
                  <p className="text-gray-500 text-sm mt-2">
                    Use the form on the left to generate your seat layout
                  </p>
                </div>
              ) : (
                <>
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
                  <div className="space-y-3 mb-8">
                    {rows.map((row) => {
                      const rowSeats = seatsByRow[row].sort(
                        (a, b) => a.column_number - b.column_number
                      );

                      return (
                        <div key={row} className="flex items-center justify-center gap-2">
                          <span className="w-8 text-center text-sm font-bold text-gray-500">
                            {row}
                          </span>

                          <div className="flex gap-2">
                            {rowSeats.map((seat) => (
                              <div key={seat.id} className="relative group">
                                <button
                                  className={`w-10 h-10 rounded-lg text-xs font-bold transition-all ${
                                    seat.seat_type === "REGULAR"
                                      ? "bg-gray-700/50 border border-gray-600/50"
                                      : seat.seat_type === "PREMIUM"
                                      ? "bg-purple-500/20 border border-purple-500/30"
                                      : "bg-amber-500/20 border border-amber-500/30"
                                  }`}
                                >
                                  {seat.column_number}
                                </button>

                                {/* Edit Menu */}
                                <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none group-hover:pointer-events-auto z-10">
                                  <div className="bg-gray-900 rounded-lg shadow-xl p-2 space-y-1 whitespace-nowrap">
                                    <p className="text-xs font-bold text-white px-2 py-1">
                                      {seat.seat_identifier}
                                    </p>
                                    <button
                                      onClick={() => handleUpdateSeatType(seat.id, "REGULAR")}
                                      className="w-full text-left px-3 py-1.5 text-xs hover:bg-gray-700 rounded"
                                    >
                                      Regular
                                    </button>
                                    <button
                                      onClick={() => handleUpdateSeatType(seat.id, "PREMIUM")}
                                      className="w-full text-left px-3 py-1.5 text-xs hover:bg-gray-700 rounded"
                                    >
                                      Premium
                                    </button>
                                    <button
                                      onClick={() => handleUpdateSeatType(seat.id, "VIP")}
                                      className="w-full text-left px-3 py-1.5 text-xs hover:bg-gray-700 rounded"
                                    >
                                      VIP
                                    </button>
                                    <button
                                      onClick={() => handleDeleteSeat(seat.id)}
                                      className="w-full text-left px-3 py-1.5 text-xs hover:bg-red-500/20 rounded text-red-400 flex items-center gap-1"
                                    >
                                      <Trash2 className="w-3 h-3" />
                                      Delete
                                    </button>
                                  </div>
                                </div>
                              </div>
                            ))}
                          </div>

                          <span className="w-8 text-center text-sm font-bold text-gray-500">
                            {row}
                          </span>
                          <button
                            onClick={() => handleDeleteRow(row)}
                            disabled={isSaving}
                            className="ml-2 px-2 py-1 text-xs rounded bg-red-500/20 text-red-300 border border-red-500/40 hover:bg-red-500/30 disabled:opacity-50"
                            title={`Delete row ${row}`}
                          >
                            Delete Row
                          </button>
                        </div>
                      );
                    })}
                  </div>

                  {/* Legend */}
                  <div className="flex flex-wrap gap-6 justify-center text-sm">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-lg bg-gray-700/50 border border-gray-600/50" />
                      <span className="text-gray-400">Regular</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-lg bg-purple-500/20 border border-purple-500/30" />
                      <span className="text-gray-400">Premium</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-lg bg-amber-500/20 border border-amber-500/30" />
                      <span className="text-gray-400">VIP</span>
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Success Toast */}
      {success && (
        <div className="fixed bottom-6 right-6 bg-green-500 text-white px-6 py-4 rounded-2xl shadow-2xl shadow-green-500/50 animate-slide-up z-50">
          <p className="font-semibold">{success}</p>
        </div>
      )}

      {/* Error Toast */}
      {error && (
        <div className="fixed bottom-6 right-6 bg-red-500 text-white px-6 py-4 rounded-2xl shadow-2xl shadow-red-500/50 animate-slide-up z-50">
          <p className="font-semibold">{error}</p>
        </div>
      )}
    </div>
  );
}
