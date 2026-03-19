import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";
import { Film, Clock } from "lucide-react";

interface Movie {
  id: string;
  title: string;
  duration_minutes: number;
  language: string;
  description: string;
}

export function Movies() {
  const [movies, setMovies] = useState<Movie[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchMovies = async () => {
      try {
        const { data } = await api.get("/movies");
        setMovies(data);
      } catch (err) {
        setError("Failed to load movies");
      } finally {
        setIsLoading(false);
      }
    };
    fetchMovies();
  }, []);

  if (isLoading) return <div className="text-center py-12">Loading movies...</div>;
  if (error) return <div className="text-red-500 text-center py-12">{error}</div>;

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-3xl font-black text-gray-900">Now Showing</h1>
        <p className="text-gray-500 mt-2">Discover and book tickets for the latest blockbuster movies.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
        {movies.length === 0 ? (
          <div className="col-span-full text-center py-12 text-gray-500 bg-white rounded-2xl border border-gray-100">No movies available playing.</div>
        ) : (
          movies.map((movie) => (
            <Link key={movie.id} to={`/movies/${movie.id}`} className="group relative bg-white rounded-2xl overflow-hidden shadow-sm hover:shadow-xl transition-all duration-300 border border-gray-100 flex flex-col h-full transform hover:-translate-y-1">
              <div className="aspect-[2/3] bg-gray-100 w-full flex items-center justify-center relative overflow-hidden group-hover:opacity-90 transition-opacity">
                <Film className="w-12 h-12 text-gray-300" />
                <div className="absolute inset-0 bg-gradient-to-t from-gray-900/80 via-transparent opacity-0 group-hover:opacity-100 transition-opacity flex items-end justify-center p-4">
                  <span className="bg-primary text-white font-bold py-2 px-6 rounded-xl w-full text-center shadow-lg shadow-primary/30">Book Now</span>
                </div>
              </div>
              <div className="p-5 flex-1 flex flex-col">
                <h3 className="font-bold text-lg text-gray-900 line-clamp-1 group-hover:text-primary transition-colors">{movie.title}</h3>
                <div className="flex items-center gap-4 mt-3 text-sm font-medium text-gray-500">
                  <span className="bg-gray-100 px-2 py-1 rounded-md">{movie.language}</span>
                  <span className="flex items-center gap-1"><Clock className="w-3 h-3"/> {movie.duration_minutes}m</span>
                </div>
              </div>
            </Link>
          ))
        )}
      </div>
    </div>
  );
}
