import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { BarChart3, Building2, TrendingUp, DollarSign, Plus, Layers, MonitorPlay, Film, X } from "lucide-react";

interface Stats { total_bookings: number; total_revenue_cents: number; top_shows: Array<{ title: string; tickets_sold: number; }>; }
interface Multiplex { id: string; name: string; city: string; }
interface Screen { id: string; name: string; capacity: number; multiplex_id: string; }
interface Show { id: string; movie_title: string; screen_name: string; start_time: string; base_price_cents: number; }
interface Movie { id: string; title: string; duration_minutes: number; language: string; description: string; }
type DashboardTab = "overview" | "theaters" | "movies" | "shows";
const DASHBOARD_TABS: Array<{ key: DashboardTab; label: string; Icon: any }> = [
  { key: "overview", label: "Overview", Icon: BarChart3 },
  { key: "theaters", label: "Theaters", Icon: Building2 },
  { key: "movies", label: "Movies", Icon: Film },
  { key: "shows", label: "Shows", Icon: MonitorPlay },
];

export function OwnerDashboard() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [multiplexes, setMultiplexes] = useState<Multiplex[]>([]);
  const [shows, setShows] = useState<Show[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<DashboardTab>("overview");

  // Create forms
  const [newMultiplex, setNewMultiplex] = useState({ name: "", city: "" });
  const [newScreen, setNewScreen] = useState({ multiplex_id: "", name: "", capacity: 80 });
  const [newMovie, setNewMovie] = useState({ title: "", duration_minutes: 120, language: "English", description: "" });
  const [newShow, setNewShow] = useState({ movie_id: "", screen_id: "", start_time: "", end_time: "", base_price_cents: 25000 });
  const [movies, setMovies] = useState<Movie[]>([]);
  const [screens, setScreens] = useState<Screen[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [showScreenModal, setShowScreenModal] = useState(false);
  const [selectedMultiplexForScreen, setSelectedMultiplexForScreen] = useState<string>("");

  const fetchAll = async () => {
    try {
      const [statsRes, mxRes, showsRes, moviesRes] = await Promise.allSettled([
        api.get("/stats/owner"),
        api.get("/multiplex"),
        api.get("/shows"),
        api.get("/movies"),
      ]);
      if (statsRes.status === "fulfilled") setStats(statsRes.value.data);
      if (mxRes.status === "fulfilled") setMultiplexes(mxRes.value.data);
      if (showsRes.status === "fulfilled") setShows(showsRes.value.data);
      if (moviesRes.status === "fulfilled") setMovies(moviesRes.value.data);

      // load all screens across multiplexes
      if (mxRes.status === "fulfilled") {
        const allScreens: Screen[] = [];
        await Promise.all(mxRes.value.data.map(async (mx: Multiplex) => {
          const res = await api.get(`/multiplex/${mx.id}/screens`).catch(() => ({ data: [] }));
          allScreens.push(...res.data);
        }));
        setScreens(allScreens);
      }
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => { fetchAll(); }, []);

  const handleCreateMultiplex = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(""); setMsg("");
    try {
      await api.post("/multiplex/create", newMultiplex);
      setMsg("Theater created successfully!"); setNewMultiplex({ name: "", city: "" }); fetchAll();
      setTimeout(() => setMsg(""), 3000);
    } catch (e: any) { setErr(e.response?.data?.detail || "Error creating theater"); }
  };

  const handleCreateScreen = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(""); setMsg("");
    try {
      await api.post(`/multiplex/${newScreen.multiplex_id}/screens`, { name: newScreen.name, capacity: newScreen.capacity });
      setMsg("Screen added successfully!"); setNewScreen({ multiplex_id: "", name: "", capacity: 80 }); 
      setShowScreenModal(false); setSelectedMultiplexForScreen(""); fetchAll();
      setTimeout(() => setMsg(""), 3000);
    } catch (e: any) { setErr(e.response?.data?.detail || "Error adding screen"); }
  };

  const handleCreateMovie = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(""); setMsg("");
    try {
      await api.post("/movies", newMovie);
      setMsg("Movie added successfully!"); setNewMovie({ title: "", duration_minutes: 120, language: "English", description: "" }); fetchAll();
      setTimeout(() => setMsg(""), 3000);
    } catch (e: any) { setErr(e.response?.data?.detail || "Error adding movie"); }
  };

  const handleCreateShow = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(""); setMsg("");
    try {
      await api.post("/shows", { ...newShow, base_price_cents: Number(newShow.base_price_cents) });
      setMsg("Show scheduled successfully!"); fetchAll();
      setTimeout(() => setMsg(""), 3000);
    } catch (e: any) { setErr(e.response?.data?.detail || "Error scheduling show"); }
  };

  const openAddScreenModal = (multiplexId: string) => {
    setSelectedMultiplexForScreen(multiplexId);
    setNewScreen({ ...newScreen, multiplex_id: multiplexId });
    setShowScreenModal(true);
  };

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="text-4xl font-black text-gray-900 mb-2">Owner Dashboard</h1>
        <p className="text-gray-600">Manage your theaters, screens, movies and track performance</p>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 bg-white p-1.5 rounded-2xl mb-8 w-fit shadow-sm border border-gray-100">
        {DASHBOARD_TABS.map(({ key, label, Icon }) => (
          <button key={key} onClick={() => setActiveTab(key)}
            className={`px-6 py-3 rounded-xl text-sm font-bold transition-all flex items-center gap-2 ${activeTab === key ? "bg-primary text-white shadow-md shadow-primary/30" : "text-gray-600 hover:text-gray-900 hover:bg-gray-50"}`}>
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </div>

      {msg && <div className="p-4 mb-6 bg-green-50 text-green-700 text-sm rounded-2xl border border-green-200 font-semibold flex items-center gap-2">
        <div className="w-2 h-2 bg-green-500 rounded-full"></div>{msg}
      </div>}
      {err && <div className="p-4 mb-6 bg-red-50 text-red-700 text-sm rounded-2xl border border-red-200 font-semibold flex items-center gap-2">
        <div className="w-2 h-2 bg-red-500 rounded-full"></div>{err}
      </div>}

      {/* OVERVIEW TAB */}
      {activeTab === "overview" && (
        <div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            {[
              { label: "Total Bookings", value: stats?.total_bookings ?? "—", icon: BarChart3, color: "bg-blue-500", bgColor: "bg-blue-50" },
              { label: "Revenue", value: stats ? `₹${((stats.total_revenue_cents) / 100).toLocaleString()}` : "—", icon: DollarSign, color: "bg-green-500", bgColor: "bg-green-50" },
              { label: "Active Shows", value: shows.length, icon: MonitorPlay, color: "bg-purple-500", bgColor: "bg-purple-50" },
            ].map(({ label, value, icon: Icon, color, bgColor }) => (
              <div key={label} className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-shadow">
                <div className="flex items-center justify-between mb-4">
                  <div className={`w-14 h-14 rounded-2xl ${bgColor} flex items-center justify-center`}>
                    <Icon className={`w-7 h-7 text-white ${color}`} />
                  </div>
                </div>
                <p className="text-3xl font-black text-gray-900 mb-1">{isLoading ? "—" : value}</p>
                <p className="text-sm text-gray-500 font-medium">{label}</p>
              </div>
            ))}
          </div>

          <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
            <h3 className="font-black text-xl text-gray-900 mb-6 flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
                <TrendingUp className="w-5 h-5 text-primary" />
              </div>
              Top Performing Shows
            </h3>
            {isLoading ? <div className="h-32 bg-gray-50 rounded-2xl animate-pulse" /> :
              stats?.top_shows?.length ? (
                <div className="space-y-4">
                  {stats.top_shows.map((s, i) => (
                    <div key={i} className="flex items-center gap-4 p-4 bg-gray-50 rounded-2xl hover:bg-gray-100 transition-colors">
                      <span className={`w-10 h-10 rounded-xl ${i === 0 ? 'bg-yellow-400' : i === 1 ? 'bg-gray-300' : 'bg-orange-400'} text-white text-sm font-black flex items-center justify-center`}>
                        #{i + 1}
                      </span>
                      <span className="flex-1 font-bold text-gray-800">{s.title}</span>
                      <span className="text-sm font-black text-primary bg-primary/10 px-4 py-2 rounded-xl">{s.tickets_sold} tickets</span>
                    </div>
                  ))}
                </div>
              ) : <p className="text-gray-400 text-center py-8">No show data yet. Schedule your first show!</p>
            }
          </div>
        </div>
      )}

      {/* THEATERS TAB */}
      {activeTab === "theaters" && (
        <div className="space-y-6">
          <div className="bg-gradient-to-br from-primary to-primary-light rounded-3xl shadow-lg p-8 text-white">
            <h3 className="font-black text-2xl mb-2 flex items-center gap-3">
              <Plus className="w-6 h-6" />Add New Theater
            </h3>
            <p className="text-white/80 mb-6">Create a new multiplex to start managing screens and shows</p>
            <form onSubmit={handleCreateMultiplex} className="flex gap-3">
              <input value={newMultiplex.name} onChange={e => setNewMultiplex(p => ({ ...p, name: e.target.value }))}
                placeholder="Theater Name (e.g., PVR Cinemas)" required 
                className="flex-1 px-5 py-3.5 border-2 border-white/20 bg-white/10 backdrop-blur rounded-2xl text-sm outline-none focus:border-white text-white placeholder-white/60" />
              <input value={newMultiplex.city} onChange={e => setNewMultiplex(p => ({ ...p, city: e.target.value }))}
                placeholder="City" required 
                className="w-40 px-5 py-3.5 border-2 border-white/20 bg-white/10 backdrop-blur rounded-2xl text-sm outline-none focus:border-white text-white placeholder-white/60" />
              <button type="submit" className="px-8 py-3.5 bg-white text-primary font-black rounded-2xl hover:bg-gray-50 transition-all text-sm shadow-lg">
                Create Theater
              </button>
            </form>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {multiplexes.length === 0 ? (
              <div className="col-span-2 bg-gray-50 rounded-3xl p-12 text-center text-gray-400 border-2 border-dashed border-gray-200">
                <Building2 className="w-16 h-16 mx-auto mb-4 opacity-40" />
                <p className="font-bold text-lg mb-2">No theaters yet</p>
                <p className="text-sm">Create your first theater above to get started!</p>
              </div>
            ) : multiplexes.map(mx => (
              <div key={mx.id} className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-all">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h4 className="font-black text-xl text-gray-900">{mx.name}</h4>
                    <p className="text-sm text-gray-500 mt-1 flex items-center gap-1">
                      <span className="w-1.5 h-1.5 bg-green-500 rounded-full"></span>{mx.city}
                    </p>
                  </div>
                  <span className="bg-primary/10 text-primary text-sm font-black px-4 py-2 rounded-xl">
                    {screens.filter(s => s.multiplex_id === mx.id).length} screens
                  </span>
                </div>
                
                <div className="space-y-2 mb-4">
                  {screens.filter(s => s.multiplex_id === mx.id).map(sc => (
                    <div key={sc.id} className="bg-gray-50 text-gray-700 text-sm font-semibold px-4 py-3 rounded-xl flex items-center justify-between group hover:bg-gray-100 transition-colors">
                      <span className="flex items-center gap-2">
                        <Layers className="w-4 h-4 text-primary" />{sc.name}
                      </span>
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-gray-500">{sc.capacity} seats</span>
                        <a href={`/owner/screens/${sc.id}/seats`}
                          className="opacity-0 group-hover:opacity-100 transition-opacity px-3 py-1.5 bg-primary text-white text-xs font-bold rounded-lg hover:bg-primary-light">
                          Configure Seats
                        </a>
                      </div>
                    </div>
                  ))}
                </div>

                <button onClick={() => openAddScreenModal(mx.id)}
                  className="w-full py-3 bg-primary/5 text-primary font-bold rounded-xl hover:bg-primary/10 transition-all text-sm flex items-center justify-center gap-2">
                  <Plus className="w-4 h-4" />Add Screen
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* MOVIES TAB */}
      {activeTab === "movies" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
            <h3 className="font-black text-2xl text-gray-900 mb-6 flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
                <Plus className="w-5 h-5 text-primary" />
              </div>
              Add New Movie
            </h3>
            <form onSubmit={handleCreateMovie} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Movie Title</label>
                  <input value={newMovie.title} onChange={e => setNewMovie(p => ({ ...p, title: e.target.value }))}
                    placeholder="e.g., Inception" required
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
                </div>
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Language</label>
                  <input value={newMovie.language} onChange={e => setNewMovie(p => ({ ...p, language: e.target.value }))}
                    placeholder="e.g., English" required
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
                </div>
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Duration (minutes)</label>
                  <input type="number" value={newMovie.duration_minutes} onChange={e => setNewMovie(p => ({ ...p, duration_minutes: Number(e.target.value) }))}
                    placeholder="120" required min={1}
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
                </div>
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Description</label>
                  <input value={newMovie.description} onChange={e => setNewMovie(p => ({ ...p, description: e.target.value }))}
                    placeholder="Brief description" required
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
                </div>
              </div>
              <button type="submit" className="w-full py-3.5 bg-primary text-white font-black rounded-xl hover:bg-primary-light transition-all shadow-md shadow-primary/20">
                Add Movie
              </button>
            </form>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {movies.length === 0 ? (
              <div className="col-span-full bg-gray-50 rounded-3xl p-12 text-center text-gray-400 border-2 border-dashed border-gray-200">
                <Film className="w-16 h-16 mx-auto mb-4 opacity-40" />
                <p className="font-bold text-lg mb-2">No movies yet</p>
                <p className="text-sm">Add your first movie above!</p>
              </div>
            ) : movies.map(m => (
              <div key={m.id} className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-all">
                <div className="w-full h-32 bg-gradient-to-br from-primary/20 to-purple-500/20 rounded-2xl mb-4 flex items-center justify-center">
                  <Film className="w-12 h-12 text-primary/40" />
                </div>
                <h4 className="font-black text-lg text-gray-900 mb-2">{m.title}</h4>
                <div className="flex items-center gap-2 text-sm text-gray-500 mb-1">
                  <span className="bg-gray-100 px-3 py-1 rounded-lg font-semibold">{m.language}</span>
                  <span className="bg-gray-100 px-3 py-1 rounded-lg font-semibold">{m.duration_minutes} min</span>
                </div>
                <p className="text-sm text-gray-600 mt-3">{m.description}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* SHOWS TAB */}
      {activeTab === "shows" && (
        <div className="space-y-6">
          <div className="bg-white rounded-3xl border border-gray-100 shadow-sm p-8">
            <h3 className="font-black text-2xl text-gray-900 mb-6 flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
                <Plus className="w-5 h-5 text-primary" />
              </div>
              Schedule New Show
            </h3>
            <form onSubmit={handleCreateShow} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Movie</label>
                  <select value={newShow.movie_id} onChange={e => setNewShow(p => ({ ...p, movie_id: e.target.value }))} required
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary bg-white">
                    <option value="">Select Movie</option>
                    {movies.map(m => <option key={m.id} value={m.id}>{m.title}</option>)}
                  </select>
                </div>
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Screen</label>
                  <select value={newShow.screen_id} onChange={e => setNewShow(p => ({ ...p, screen_id: e.target.value }))} required
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary bg-white">
                    <option value="">Select Screen</option>
                    {screens.map(s => <option key={s.id} value={s.id}>{multiplexes.find(m => m.id === s.multiplex_id)?.name} - {s.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Start Time</label>
                  <input type="datetime-local" value={newShow.start_time} onChange={e => setNewShow(p => ({ ...p, start_time: e.target.value }))} required
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
                </div>
                <div>
                  <label className="text-sm font-bold text-gray-700 mb-2 block">End Time</label>
                  <input type="datetime-local" value={newShow.end_time} onChange={e => setNewShow(p => ({ ...p, end_time: e.target.value }))} required
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
                </div>
                <div className="md:col-span-2">
                  <label className="text-sm font-bold text-gray-700 mb-2 block">Ticket Price (₹)</label>
                  <input type="number" value={newShow.base_price_cents / 100} onChange={e => setNewShow(p => ({ ...p, base_price_cents: Math.round(Number(e.target.value) * 100) }))} required min={1}
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
                </div>
              </div>
              <button type="submit" className="w-full py-3.5 bg-primary text-white font-black rounded-xl hover:bg-primary-light transition-all shadow-md shadow-primary/20">
                Schedule Show
              </button>
            </form>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {shows.length === 0 ? (
              <div className="col-span-full bg-gray-50 rounded-3xl p-12 text-center text-gray-400 border-2 border-dashed border-gray-200">
                <MonitorPlay className="w-16 h-16 mx-auto mb-4 opacity-40" />
                <p className="font-bold text-lg mb-2">No shows scheduled</p>
                <p className="text-sm">Schedule your first show above!</p>
              </div>
            ) : shows.map((s: any) => (
              <div key={s.id} className="bg-white rounded-3xl border border-gray-100 shadow-sm p-6 hover:shadow-md transition-all">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex-1">
                    <h4 className="font-black text-lg text-gray-900 mb-1">{s.movie_title}</h4>
                    <p className="text-sm text-gray-500">{s.multiplex_name} · {s.screen_name}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-black text-2xl text-primary">₹{(s.base_price_cents / 100).toFixed(0)}</p>
                  </div>
                </div>
                <div className="bg-gray-50 rounded-xl p-3">
                  <p className="text-sm font-semibold text-gray-700">
                    {new Date(s.start_time).toLocaleString("en-IN", { 
                      weekday: "short", 
                      month: "short", 
                      day: "numeric", 
                      hour: "2-digit", 
                      minute: "2-digit" 
                    })}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Add Screen Modal */}
      {showScreenModal && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-3xl shadow-2xl max-w-md w-full p-8 relative">
            <button onClick={() => { setShowScreenModal(false); setSelectedMultiplexForScreen(""); }}
              className="absolute top-6 right-6 w-10 h-10 rounded-xl bg-gray-100 hover:bg-gray-200 flex items-center justify-center transition-colors">
              <X className="w-5 h-5 text-gray-600" />
            </button>
            
            <h3 className="font-black text-2xl text-gray-900 mb-2">Add New Screen</h3>
            <p className="text-gray-500 mb-6">Add a screen to {multiplexes.find(m => m.id === selectedMultiplexForScreen)?.name}</p>
            
            <form onSubmit={handleCreateScreen} className="space-y-4">
              <div>
                <label className="text-sm font-bold text-gray-700 mb-2 block">Screen Name</label>
                <input value={newScreen.name} onChange={e => setNewScreen(p => ({ ...p, name: e.target.value }))}
                  placeholder="e.g., Screen 1, IMAX, Gold Class" required
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
              </div>
              <div>
                <label className="text-sm font-bold text-gray-700 mb-2 block">Seating Capacity</label>
                <input type="number" value={newScreen.capacity} onChange={e => setNewScreen(p => ({ ...p, capacity: Number(e.target.value) }))}
                  placeholder="80" required min={1}
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary" />
                <p className="text-xs text-gray-500 mt-2">Typical capacity: 50-200 seats</p>
              </div>
              <div className="flex gap-3 pt-4">
                <button type="button" onClick={() => { setShowScreenModal(false); setSelectedMultiplexForScreen(""); }}
                  className="flex-1 py-3 bg-gray-100 text-gray-700 font-bold rounded-xl hover:bg-gray-200 transition-all">
                  Cancel
                </button>
                <button type="submit"
                  className="flex-1 py-3 bg-primary text-white font-bold rounded-xl hover:bg-primary-light transition-all shadow-md shadow-primary/20">
                  Add Screen
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
