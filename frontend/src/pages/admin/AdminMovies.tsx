import { useState, useEffect } from "react";
import { Film, Clock, Globe, Search, Plus, Edit2, Trash2, X } from "lucide-react";
import { api } from "../../lib/api";

interface Movie {
  id: string;
  title: string;
  duration_minutes: number;
  language: string;
  description: string;
  created_at: string;
}

export function AdminMovies() {
  const [movies, setMovies] = useState<Movie[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingMovie, setEditingMovie] = useState<Movie | null>(null);
  const [notification, setNotification] = useState<{ type: "success" | "error"; message: string } | null>(null);

  const [formData, setFormData] = useState({
    title: "",
    duration_minutes: "",
    language: "",
    description: "",
  });

  useEffect(() => {
    fetchMovies();
  }, []);

  const fetchMovies = async () => {
    try {
      setIsLoading(true);
      const response = await api.get("/movies");
      setMovies(response.data);
    } catch (error) {
      console.error("Failed to fetch movies:", error);
      showNotification("error", "Failed to load movies");
    } finally {
      setIsLoading(false);
    }
  };

  const handleAddMovie = async () => {
    try {
      await api.post("/movies", {
        ...formData,
        duration_minutes: parseInt(formData.duration_minutes),
      });
      showNotification("success", "Movie added successfully!");
      setShowAddModal(false);
      resetForm();
      fetchMovies();
    } catch (error: any) {
      showNotification("error", error.response?.data?.detail || "Failed to add movie");
    }
  };

  const handleUpdateMovie = async () => {
    if (!editingMovie) return;

    try {
      await api.put(`/admin/movies/${editingMovie.id}`, {
        ...formData,
        duration_minutes: parseInt(formData.duration_minutes),
      });
      showNotification("success", "Movie updated successfully!");
      setEditingMovie(null);
      resetForm();
      fetchMovies();
    } catch (error: any) {
      showNotification("error", error.response?.data?.detail || "Failed to update movie");
    }
  };

  const handleDeleteMovie = async (movieId: string) => {
    if (!confirm("Are you sure you want to delete this movie? This action cannot be undone.")) {
      return;
    }

    try {
      await api.delete(`/admin/movies/${movieId}`);
      showNotification("success", "Movie deleted successfully");
      fetchMovies();
    } catch (error: any) {
      showNotification("error", error.response?.data?.detail || "Failed to delete movie");
    }
  };

  const openEditModal = (movie: Movie) => {
    setEditingMovie(movie);
    setFormData({
      title: movie.title,
      duration_minutes: movie.duration_minutes.toString(),
      language: movie.language,
      description: movie.description,
    });
  };

  const resetForm = () => {
    setFormData({
      title: "",
      duration_minutes: "",
      language: "",
      description: "",
    });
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

  const filteredMovies = movies.filter(
    (movie) =>
      movie.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      movie.language.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (isLoading) {
    return (
      <div className="p-8">
        <div className="space-y-6">
          <div className="h-12 bg-gray-100 rounded-2xl animate-pulse" />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className="h-64 bg-gray-100 rounded-3xl animate-pulse" />
            ))}
          </div>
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
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-4xl font-black text-gray-900 mb-2">Movies Management</h1>
          <p className="text-gray-500 font-medium">Manage all movies on the platform</p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="px-6 py-3 bg-[#FF6B6B] text-white font-bold rounded-xl hover:bg-[#FF8787] transition-all shadow-md shadow-[#FF6B6B]/20 flex items-center gap-2"
        >
          <Plus className="w-5 h-5" />
          Add Movie
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6">
          <div className="w-14 h-14 rounded-2xl bg-blue-50 flex items-center justify-center mb-4">
            <Film className="w-7 h-7 text-blue-500" />
          </div>
          <p className="text-3xl font-black text-gray-900 mb-1">{movies.length}</p>
          <p className="text-sm text-gray-500 font-medium">Total Movies</p>
        </div>

        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6">
          <div className="w-14 h-14 rounded-2xl bg-purple-50 flex items-center justify-center mb-4">
            <Globe className="w-7 h-7 text-purple-500" />
          </div>
          <p className="text-3xl font-black text-gray-900 mb-1">
            {new Set(movies.map((m) => m.language)).size}
          </p>
          <p className="text-sm text-gray-500 font-medium">Languages</p>
        </div>

        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6">
          <div className="w-14 h-14 rounded-2xl bg-green-50 flex items-center justify-center mb-4">
            <Clock className="w-7 h-7 text-green-500" />
          </div>
          <p className="text-3xl font-black text-gray-900 mb-1">
            {Math.round(movies.reduce((sum, m) => sum + m.duration_minutes, 0) / movies.length) || 0}
          </p>
          <p className="text-sm text-gray-500 font-medium">Avg Duration (min)</p>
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
            placeholder="Search by title or language..."
            className="w-full pl-12 pr-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
          />
        </div>
      </div>

      {/* Movies Grid */}
      {filteredMovies.length === 0 ? (
        <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-12 text-center text-gray-400">
          <Film className="w-16 h-16 mx-auto mb-4 opacity-40" />
          <p className="font-bold text-lg mb-2">No movies found</p>
          <p className="text-sm">Try adjusting your search or add a new movie</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredMovies.map((movie) => (
            <div key={movie.id} className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between mb-4">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#FF6B6B] to-[#FF8787] flex items-center justify-center">
                  <Film className="w-6 h-6 text-white" />
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => openEditModal(movie)}
                    className="p-2 bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 transition-colors"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDeleteMovie(movie.id)}
                    className="p-2 bg-red-50 text-red-600 rounded-lg hover:bg-red-100 transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <h3 className="text-lg font-black text-gray-900 mb-2">{movie.title}</h3>
              <p className="text-sm text-gray-600 mb-4 line-clamp-2">{movie.description}</p>

              <div className="flex items-center gap-4 text-sm mb-4">
                <span className="flex items-center gap-1 text-gray-600">
                  <Clock className="w-4 h-4" />
                  {movie.duration_minutes} min
                </span>
                <span className="flex items-center gap-1 text-gray-600">
                  <Globe className="w-4 h-4" />
                  {movie.language}
                </span>
              </div>

              <div className="pt-4 border-t border-gray-100">
                <p className="text-xs text-gray-500">Added {formatDate(movie.created_at)}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add/Edit Modal */}
      {(showAddModal || editingMovie) && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-3xl shadow-2xl max-w-2xl w-full p-8 relative max-h-[90vh] overflow-y-auto">
            <button
              onClick={() => {
                setShowAddModal(false);
                setEditingMovie(null);
                resetForm();
              }}
              className="absolute top-6 right-6 w-10 h-10 rounded-xl bg-gray-100 hover:bg-gray-200 flex items-center justify-center transition-colors"
            >
              <X className="w-5 h-5 text-gray-600" />
            </button>

            <h2 className="text-2xl font-black text-gray-900 mb-6">
              {editingMovie ? "Edit Movie" : "Add New Movie"}
            </h2>

            <div className="space-y-4">
              <div>
                <label className="text-sm font-bold text-gray-700 mb-2 block">Movie Title</label>
                <input
                  type="text"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
                  placeholder="Enter movie title"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Duration (minutes)</label>
                  <input
                    type="number"
                    value={formData.duration_minutes}
                    onChange={(e) => setFormData({ ...formData, duration_minutes: e.target.value })}
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
                    placeholder="120"
                  />
                </div>

                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Language</label>
                  <input
                    type="text"
                    value={formData.language}
                    onChange={(e) => setFormData({ ...formData, language: e.target.value })}
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B]"
                    placeholder="English"
                  />
                </div>
              </div>

              <div>
                <label className="text-sm font-bold text-gray-700 mb-2 block">Description</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  rows={4}
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-[#FF6B6B]/20 focus:border-[#FF6B6B] resize-none"
                  placeholder="Enter movie description"
                />
              </div>

              <button
                onClick={editingMovie ? handleUpdateMovie : handleAddMovie}
                className="w-full px-6 py-3 bg-[#FF6B6B] text-white font-bold rounded-xl hover:bg-[#FF8787] transition-all shadow-md shadow-[#FF6B6B]/20"
              >
                {editingMovie ? "Update Movie" : "Add Movie"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
