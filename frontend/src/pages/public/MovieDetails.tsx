import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../../lib/api";
import { Clock, Globe, Calendar, ChevronLeft, Ticket } from "lucide-react";

interface Movie { id: string; title: string; duration_minutes: number; language: string; description: string | null; }
interface Show { id: string; movie_id: string; movie_title: string; screen_name: string; multiplex_name: string; start_time: string; base_price_cents: number; }

const BANNERS = ["#0F5C5E", "#1a3a4a", "#2d1b69", "#4a1942", "#1a4a2e"];

export function MovieDetails() {
  const { id } = useParams<{ id: string }>();
  const [movie, setMovie] = useState<Movie | null>(null);
  const [shows, setShows] = useState<Show[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showsLoading, setShowsLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    api.get("/movies").then(({ data }) => {
      setMovie(data.find((m: Movie) => m.id === id) ?? null);
    }).finally(() => setIsLoading(false));

    // Fetch public shows list
    api.get("/shows/public").then(({ data }) => {
      setShows((data as Show[]).filter(s => s.movie_id === id));
    }).catch(() => {
      // fallback: try auth shows endpoint
      api.get("/shows").then(({ data }) => {
        setShows((data as Show[]).filter((s: Show) => s.movie_id === id));
      }).catch(() => {});
    }).finally(() => setShowsLoading(false));
  }, [id]);

  const bgColor = BANNERS[Math.floor(Math.random() * BANNERS.length)];

  if (isLoading) return <div className="flex items-center justify-center h-64 text-gray-400">Loading...</div>;
  if (!movie) return <div className="text-center py-12 text-gray-500">Movie not found.</div>;

  return (
    <div>
      <Link to="/movies" className="flex items-center gap-1 text-primary font-semibold text-sm mb-6 hover:underline">
        <ChevronLeft className="w-4 h-4" /> Back to Movies
      </Link>

      {/* Hero banner */}
      <div className="rounded-3xl overflow-hidden mb-8" style={{ background: `linear-gradient(135deg, ${bgColor}, ${bgColor}99)` }}>
        <div className="p-8 md:p-12 flex flex-col md:flex-row gap-8 items-start">
          <div className="w-32 h-44 rounded-2xl bg-white/10 border border-white/20 flex items-center justify-center flex-shrink-0">
            <span className="text-white/40 text-4xl font-black">{movie.title[0]}</span>
          </div>
          <div className="text-white">
            <h1 className="text-3xl md:text-4xl font-black leading-tight">{movie.title}</h1>
            <div className="flex flex-wrap gap-4 mt-4 text-white/70 text-sm">
              <span className="flex items-center gap-1.5"><Clock className="w-4 h-4" /> {movie.duration_minutes} min</span>
              <span className="flex items-center gap-1.5"><Globe className="w-4 h-4" /> {movie.language}</span>
            </div>
            {movie.description && <p className="mt-4 text-white/80 text-sm leading-relaxed max-w-xl">{movie.description}</p>}
          </div>
        </div>
      </div>

      {/* Shows */}
      <div>
        <h2 className="text-xl font-black text-gray-900 mb-4 flex items-center gap-2">
          <Calendar className="w-5 h-5 text-primary" /> Available Shows
        </h2>

        {showsLoading ? (
          <div className="space-y-3">
            {[...Array(3)].map((_, i) => <div key={i} className="h-20 bg-gray-100 rounded-2xl animate-pulse" />)}
          </div>
        ) : shows.length === 0 ? (
          <div className="bg-gray-50 rounded-2xl p-10 text-center text-gray-400 border border-gray-100">
            <Ticket className="w-8 h-8 mx-auto mb-3 opacity-40" />
            <p className="font-semibold">No shows available for this movie.</p>
            <p className="text-sm mt-1">Check back later or browse other movies.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {shows.map(show => (
              <div key={show.id} className="bg-white rounded-2xl border border-gray-100 p-5 flex items-center justify-between hover:shadow-md transition-shadow">
                <div>
                  <p className="font-bold text-gray-900">{show.multiplex_name}</p>
                  <p className="text-sm text-gray-500 mt-0.5">{show.screen_name}</p>
                  <div className="flex items-center gap-3 mt-2 text-xs text-gray-400">
                    <span className="flex items-center gap-1"><Calendar className="w-3 h-3" />
                      {new Date(show.start_time).toLocaleString("en-IN", { weekday: "short", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}
                    </span>
                  </div>
                </div>
                <div className="text-right flex-shrink-0 ml-4">
                  <p className="text-lg font-black text-primary">₹{(show.base_price_cents / 100).toFixed(0)}</p>
                  <p className="text-xs text-gray-400 mb-2">per seat</p>
                  <Link to={`/booking/${show.id}`}
                    className="inline-block px-5 py-2 bg-primary text-white text-sm font-bold rounded-xl hover:bg-primary-light transition-all shadow-md shadow-primary/20 active:scale-95">
                    Select Seats
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
