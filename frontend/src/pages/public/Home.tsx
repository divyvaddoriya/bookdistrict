import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";
import { Film, Clock, ChevronRight, Popcorn } from "lucide-react";

interface Movie { id: string; title: string; duration_minutes: number; language: string; description: string | null; }

const GENRES = ["Action", "Drama", "Sci-Fi", "Thriller", "Comedy", "Romance"];
const BANNERS = ["#0F5C5E", "#1a3a4a", "#2d1b69", "#4a1942", "#1a4a2e", "#4a3000"];

export function Home() {
  const [movies, setMovies] = useState<Movie[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get("/movies").catch(() => ({ data: [] })),
    ]).then(([moviesRes]) => {
      setMovies(moviesRes.data);
    }).finally(() => setIsLoading(false));
  }, []);

  const featured = movies.slice(0, 3);
  const all = movies;

  return (
    <div className="space-y-12">
      {/* Hero Carousel */}
      <section>
        {isLoading ? (
          <div className="h-64 bg-gray-100 rounded-3xl animate-pulse" />
        ) : featured.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {featured.map((movie, i) => (
              <Link key={movie.id} to={`/movies/${movie.id}`}
                className="relative rounded-3xl overflow-hidden h-56 group cursor-pointer"
                style={{ background: `linear-gradient(135deg, ${BANNERS[i]}, ${BANNERS[i + 1] || BANNERS[0]})` }}>
                <div className="absolute inset-0 flex flex-col justify-end p-6">
                  <div className="absolute inset-0 bg-gradient-to-t from-black/70 to-transparent" />
                  <div className="relative z-10">
                    <p className="text-white/70 text-xs font-semibold uppercase tracking-widest mb-1">{movie.language}</p>
                    <h3 className="text-white font-black text-xl leading-tight">{movie.title}</h3>
                    <div className="flex items-center gap-2 mt-2">
                      <span className="text-white/70 text-xs flex items-center gap-1"><Clock className="w-3 h-3" />{movie.duration_minutes}m</span>
                      <span className="ml-auto bg-white/20 backdrop-blur-sm text-white text-xs font-bold px-3 py-1 rounded-full border border-white/30 group-hover:bg-white group-hover:text-primary transition-all">
                        Book Now →
                      </span>
                    </div>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="h-56 bg-gradient-to-br from-primary to-accent rounded-3xl flex items-center justify-center">
            <Popcorn className="w-12 h-12 text-white/50" />
          </div>
        )}
      </section>

      {/* Now Showing */}
      <section>
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-black text-gray-900">Now Showing</h2>
            <p className="text-sm text-gray-500 mt-1">Latest releases playing near you</p>
          </div>
          <Link to="/movies" className="flex items-center gap-1 text-primary font-bold text-sm hover:underline">
            View All <ChevronRight className="w-4 h-4" />
          </Link>
        </div>

        {isLoading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-4">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="aspect-[2/3] bg-gray-100 rounded-2xl animate-pulse" />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-4">
            {all.map((movie, i) => (
              <Link key={movie.id} to={`/movies/${movie.id}`}
                className="group flex flex-col rounded-2xl overflow-hidden bg-white border border-gray-100 shadow-sm hover:shadow-xl hover:-translate-y-1 transition-all duration-300">
                <div
                  className="aspect-[2/3] flex items-center justify-center relative"
                  style={{ background: `linear-gradient(160deg, ${BANNERS[i % BANNERS.length]}cc, ${BANNERS[(i + 2) % BANNERS.length]}cc)` }}>
                  <Film className="w-10 h-10 text-white/40" />
                  <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition-all flex items-center justify-center opacity-0 group-hover:opacity-100">
                    <span className="bg-white text-primary text-xs font-bold px-3 py-1.5 rounded-full shadow-lg">Book</span>
                  </div>
                </div>
                <div className="p-3">
                  <p className="font-bold text-gray-900 text-sm line-clamp-1">{movie.title}</p>
                  <p className="text-xs text-gray-400 mt-0.5 flex items-center gap-1"><Clock className="w-3 h-3" />{movie.duration_minutes}m</p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Genres */}
      <section>
        <h2 className="text-2xl font-black text-gray-900 mb-6">Browse by Genre</h2>
        <div className="flex flex-wrap gap-3">
          {GENRES.map((g, i) => (
            <button key={g}
              className="px-5 py-2.5 rounded-2xl font-bold text-sm transition-all hover:scale-105 active:scale-95"
              style={{ background: `${BANNERS[i % BANNERS.length]}22`, color: BANNERS[i % BANNERS.length] }}>
              {g}
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
