import { useState, useEffect } from "react";
import { Building2, MapPin, Monitor, Users, Search, Eye, Trash2 } from "lucide-react";
import { api } from "../../lib/api";

interface Multiplex {
  id: string;
  name: string;
  city: string;
  owner_name: string;
  owner_email: string;
  screen_count: number;
  total_capacity: number;
  created_at: string;
}

interface Screen {
  id: string;
  name: string;
  capacity: number;
  created_at: string;
}

export function AdminMultiplex() {
  const [multiplexes, setMultiplexes] = useState<Multiplex[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedMultiplex, setSelectedMultiplex] = useState<Multiplex | null>(null);
  const [screens, setScreens] = useState<Screen[]>([]);
  const [isLoadingScreens, setIsLoadingScreens] = useState(false);
  const [notification, setNotification] = useState<{ type: "success" | "error"; message: string } | null>(null);

  useEffect(() => {
    fetchMultiplexes();
  }, []);

  const fetchMultiplexes = async () => {
    try {
      setIsLoading(true);
      const response = await api.get("/admin/multiplexes");
      setMultiplexes(response.data);
    } catch (error) {
      console.error("Failed to fetch multiplexes:", error);
      showNotification("error", "Failed to load multiplexes");
    } finally {
      setIsLoading(false);
    }
  };

  const fetchScreens = async (multiplexId: string) => {
    try {
      setIsLoadingScreens(true);
      const response = await api.get(`/multiplex/${multiplexId}/screens`);
      setScreens(response.data);
    } catch (error) {
      console.error("Failed to fetch screens:", error);
      showNotification("error", "Failed to load screens");
    } finally {
      setIsLoadingScreens(false);
    }
  };

  const handleViewDetails = (multiplex: Multiplex) => {
    setSelectedMultiplex(multiplex);
    fetchScreens(multiplex.id);
  };

  const handleDeleteMultiplex = async (multiplexId: string) => {
    if (!confirm("Are you sure you want to delete this multiplex? This action cannot be undone.")) {
      return;
    }

    try {
      await api.delete(`/admin/multiplex/${multiplexId}`);
      showNotification("success", "Multiplex deleted successfully");
      fetchMultiplexes();
      if (selectedMultiplex?.id === multiplexId) {
        setSelectedMultiplex(null);
      }
    } catch (error: any) {
      showNotification("error", error.response?.data?.detail || "Failed to delete multiplex");
    }
  };

  const showNotification = (type: "success" | "error", message: string) => {
    setNotification({ type, message });
    setTimeout(() => setNotification(null), 3000);
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  };

  const filteredMultiplexes = multiplexes.filter(
    (multiplex) =>
      multiplex.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      multiplex.city.toLowerCase().includes(searchQuery.toLowerCase()) ||
      multiplex.owner_name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (isLoading) {
    return (
      <div className="p-8">
        <div className="space-y-6">
          <div className="h-12 bg-gray-100 rounded-2xl animate-pulse" />
          <div className="h-96 bg-gray-100 rounded-3xl animate-pulse" />
        </div>
      </div>
    );
  }

  return (
    <div className="p-8">
      {/* Notification */}
      {notification && (
        <div
          className={`mb-6 p-4 rounded-2xl border ${
            notification.type === "success"
              ? "bg-green-50 text-green-700 border-green-200"
              : "bg-red-50 text-red-700 border-red-200"
          }`}
        >
          <p className="font-semibold">{notification.message}</p>
        </div>
      )}

      {/* Header */}
      <div className="mb-8">
        <h1 className="text-4xl font-black text-gray-900 mb-2">Multiplex Management</h1>
        <p className="text-gray-500 font-medium">View and manage all multiplexes on the platform</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6">
          <div className="w-14 h-14 rounded-2xl bg-blue-50 flex items-center justify-center mb-4">
            <Building2 className="w-7 h-7 text-blue-500" />
          </div>
          <p className="text-3xl font-black text-gray-900 mb-1">{multiplexes.length}</p>
          <p className="text-sm text-gray-500 font-medium">Total Multiplexes</p>
        </div>

        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6">
          <div className="w-14 h-14 rounded-2xl bg-purple-50 flex items-center justify-center mb-4">
            <Monitor className="w-7 h-7 text-purple-500" />
          </div>
          <p className="text-3xl font-black text-gray-900 mb-1">
            {multiplexes.reduce((sum, m) => sum + m.screen_count, 0)}
          </p>
          <p className="text-sm text-gray-500 font-medium">Total Screens</p>
        </div>

        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6">
          <div className="w-14 h-14 rounded-2xl bg-green-50 flex items-center justify-center mb-4">
            <Users className="w-7 h-7 text-green-500" />
          </div>
          <p className="text-3xl font-black text-gray-900 mb-1">
            {multiplexes.reduce((sum, m) => sum + m.total_capacity, 0)}
          </p>
          <p className="text-sm text-gray-500 font-medium">Total Capacity</p>
        </div>
      </div>

      {/* Search */}
      <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 mb-6">
        <div className="relative">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by name, city, or owner..."
            className="w-full pl-12 pr-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Multiplexes List */}
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm overflow-hidden">
          <div className="p-6 border-b border-gray-100">
            <h2 className="text-xl font-black text-gray-900">All Multiplexes</h2>
          </div>

          {filteredMultiplexes.length === 0 ? (
            <div className="p-12 text-center text-gray-400">
              <Building2 className="w-16 h-16 mx-auto mb-4 opacity-40" />
              <p className="font-bold text-lg mb-2">No multiplexes found</p>
              <p className="text-sm">Try adjusting your search query</p>
            </div>
          ) : (
            <div className="divide-y divide-gray-100 max-h-[600px] overflow-y-auto">
              {filteredMultiplexes.map((multiplex) => (
                <div
                  key={multiplex.id}
                  className={`p-6 hover:bg-gray-50 transition-colors cursor-pointer ${
                    selectedMultiplex?.id === multiplex.id ? "bg-blue-50" : ""
                  }`}
                  onClick={() => handleViewDetails(multiplex)}
                >
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <h3 className="text-lg font-black text-gray-900 mb-1">{multiplex.name}</h3>
                      <p className="text-sm text-gray-500 flex items-center gap-1">
                        <MapPin className="w-4 h-4" />
                        {multiplex.city}
                      </p>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleViewDetails(multiplex);
                        }}
                        className="p-2 bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 transition-colors"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteMultiplex(multiplex.id);
                        }}
                        className="p-2 bg-red-50 text-red-600 rounded-lg hover:bg-red-100 transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  <div className="flex items-center gap-4 text-sm">
                    <span className="text-gray-600">
                      <span className="font-bold text-gray-900">{multiplex.screen_count}</span> screens
                    </span>
                    <span className="text-gray-600">
                      <span className="font-bold text-gray-900">{multiplex.total_capacity}</span> seats
                    </span>
                  </div>

                  <div className="mt-3 pt-3 border-t border-gray-100">
                    <p className="text-xs text-gray-500">
                      Owner: <span className="font-semibold text-gray-700">{multiplex.owner_name}</span>
                    </p>
                    <p className="text-xs text-gray-500">Added {formatDate(multiplex.created_at)}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Details Panel */}
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm overflow-hidden">
          {!selectedMultiplex ? (
            <div className="p-12 text-center text-gray-400">
              <Eye className="w-16 h-16 mx-auto mb-4 opacity-40" />
              <p className="font-bold text-lg mb-2">No multiplex selected</p>
              <p className="text-sm">Click on a multiplex to view details</p>
            </div>
          ) : (
            <>
              <div className="p-6 border-b border-gray-100">
                <h2 className="text-xl font-black text-gray-900 mb-1">{selectedMultiplex.name}</h2>
                <p className="text-sm text-gray-500">{selectedMultiplex.city}</p>
              </div>

              <div className="p-6 space-y-6">
                {/* Owner Info */}
                <div>
                  <h3 className="text-sm font-bold text-gray-700 mb-3">Owner Information</h3>
                  <div className="bg-gray-50 rounded-2xl p-4">
                    <p className="text-sm font-semibold text-gray-900">{selectedMultiplex.owner_name}</p>
                    <p className="text-xs text-gray-500">{selectedMultiplex.owner_email}</p>
                  </div>
                </div>

                {/* Screens */}
                <div>
                  <h3 className="text-sm font-bold text-gray-700 mb-3">Screens ({screens.length})</h3>
                  {isLoadingScreens ? (
                    <div className="space-y-2">
                      {[1, 2, 3].map((i) => (
                        <div key={i} className="h-16 bg-gray-100 rounded-2xl animate-pulse" />
                      ))}
                    </div>
                  ) : screens.length === 0 ? (
                    <div className="bg-gray-50 rounded-2xl p-8 text-center text-gray-400">
                      <Monitor className="w-12 h-12 mx-auto mb-2 opacity-40" />
                      <p className="text-sm font-semibold">No screens yet</p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {screens.map((screen) => (
                        <div key={screen.id} className="bg-gray-50 rounded-2xl p-4 flex items-center justify-between">
                          <div>
                            <p className="text-sm font-bold text-gray-900">{screen.name}</p>
                            <p className="text-xs text-gray-500">{screen.capacity} seats</p>
                          </div>
                          <div className="w-10 h-10 rounded-xl bg-white flex items-center justify-center">
                            <Monitor className="w-5 h-5 text-gray-400" />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
