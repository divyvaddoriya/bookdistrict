import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

interface ProtectedRouteProps {
  allowedRoles?: Array<"USER" | "HOST" | "MULTIPLEX_OWNER" | "ADMIN">;
  requireApproval?: boolean;
}

export function ProtectedRoute({ allowedRoles, requireApproval }: ProtectedRouteProps) {
  const { user, isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <div className="min-h-screen flex items-center justify-center">Loading...</div>;
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }

  if (requireApproval && user.approval_status !== "APPROVED") {
    // Basic screen for pending users
    return (
      <div className="min-h-screen flex items-center justify-center p-4">
        <div className="max-w-md bg-white p-6 rounded-2xl shadow border border-gray-100 text-center">
          <h2 className="text-xl font-bold text-gray-900 mb-2">Account Pending Approval</h2>
          <p className="text-gray-600">Your account is currently pending approval by an administrator. You will not have access to dashboard features until approved.</p>
        </div>
      </div>
    );
  }

  return <Outlet />;
}

export function PublicOnlyRoute() {
  const { isAuthenticated, isLoading, user } = useAuth();

  if (isLoading) {
    return <div className="min-h-screen flex items-center justify-center">Loading...</div>;
  }

  if (isAuthenticated && user) {
    if (user.role === "ADMIN") return <Navigate to="/admin/dashboard" replace />;
    if (user.role === "MULTIPLEX_OWNER") return <Navigate to="/owner/dashboard" replace />;
    return <Navigate to="/dashboard" replace />;
  }

  return <Outlet />;
}
