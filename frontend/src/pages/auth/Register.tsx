import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { api } from "../../lib/api";

export function Register() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState<"REQUEST" | "VERIFY">("REQUEST");
  const [identifier, setIdentifier] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"USER" | "MULTIPLEX_OWNER">("USER");
  const [otp, setOtp] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSendOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);
    try {
      await api.post("/auth/send-otp-register", {
        identifier: identifier.trim().toLowerCase(),
        full_name: name,
        role: role,
        password: password
      });
      setStep("VERIFY");
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(Array.isArray(detail) ? detail[0]?.msg : (detail || "Failed to send OTP"));
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);
    try {
      const { data } = await api.post("/auth/verify-otp", {
        identifier: identifier.trim().toLowerCase(),
        code: otp,
        purpose: "REGISTER",
      });
      login(data.access_token, data.refresh_token);

      // Explicit redirect based on role
      const role = data.user.role;
      if (role === "ADMIN") navigate("/admin/dashboard");
      else if (role === "MULTIPLEX_OWNER") navigate("/owner/dashboard");
      else navigate("/dashboard");
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(Array.isArray(detail) ? detail[0]?.msg : (detail || "Failed to register"));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Create Account</h1>
      <p className="text-gray-500 mb-6 text-sm">Join BookDistrict today</p>

      {error && <div className="p-3 mb-6 bg-red-50 text-red-700 text-sm rounded-xl font-medium border border-red-200">{error}</div>}

      {step === "REQUEST" ? (
        <form onSubmit={handleSendOtp} className="space-y-4">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Full Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
              placeholder="John Doe"
              required
            />
          </div>
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Email</label>
            <input
              type="email"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
              placeholder="you@example.com"
              required
            />
          </div>
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
              placeholder="••••••••"
              required
              minLength={8}
            />
            <p className="text-xs text-gray-400 mt-1">Minimum 8 characters</p>
          </div>
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">I want to...</label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value as any)}
              className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
            >
              <option value="USER">Book movie tickets</option>
              <option value="MULTIPLEX_OWNER">List my multiplex and shows</option>
            </select>
          </div>
          <button
            type="submit"
            disabled={isLoading}
            className="w-full py-3 bg-primary text-white font-bold rounded-xl hover:bg-primary-light transition-all shadow-md active:scale-95 disabled:opacity-50 mt-2"
          >
            {isLoading ? "Sending..." : "Create Account"}
          </button>
          
          <div className="text-center mt-4">
            <span className="text-sm text-gray-500">Already have an account? </span>
            <Link to="/login" className="text-sm text-primary font-bold hover:underline">Sign In</Link>
          </div>
        </form>
      ) : (
        <form onSubmit={handleVerifyOtp} className="space-y-4">
          <div>
             <label className="block text-sm font-semibold text-gray-700 mb-1">Enter Verification Code</label>
             <p className="text-xs text-gray-400 mb-2">Sent to {identifier}</p>
             <input
              type="text"
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
              className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-xl focus:bg-white focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all text-center tracking-widest text-lg font-bold"
              placeholder="000000"
              required
              maxLength={6}
            />
          </div>
          <button
            type="submit"
            disabled={isLoading}
            className="w-full py-3 bg-primary text-white font-bold rounded-xl hover:bg-primary-light transition-all shadow-md active:scale-95 disabled:opacity-50"
          >
            {isLoading ? "Creating..." : "Verify & Finish"}
          </button>
        </form>
      )}
    </div>
  );
}
