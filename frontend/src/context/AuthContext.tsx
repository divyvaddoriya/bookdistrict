import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { getToken, parseJwt, clearTokens, setToken, setRefreshToken } from "../lib/auth";

type Role = "USER" | "HOST" | "MULTIPLEX_OWNER" | "ADMIN";
type ApprovalStatus = "PENDING" | "APPROVED" | "REJECTED";

interface User {
  id: string;
  role: Role;
  approval_status: ApprovalStatus;
  exp?: number;
}

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (token: string, refreshToken: string) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  isAuthenticated: false,
  isLoading: true,
  login: () => {},
  logout: () => {},
});

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const initAuth = () => {
      const token = getToken();
      if (token) {
        const decoded = parseJwt(token);
        if (decoded && decoded.exp * 1000 > Date.now()) {
          // Token is valid
          setUser({
            id: decoded.sub,
            role: decoded.role,
            approval_status: decoded.approval_status || "APPROVED",
          });
        }
      }
      setIsLoading(false);
    };

    initAuth();
  }, []);

  const login = (token: string, refreshToken: string) => {
    setToken(token);
    setRefreshToken(refreshToken);
    const decoded = parseJwt(token);
    console.log("DEBUG AUTH: Decoded token", decoded);
    if (decoded) {
      setUser({
        id: decoded.sub,
        role: decoded.role,
        approval_status: decoded.approval_status || "APPROVED",
      });
    } else {
      console.error("DEBUG AUTH: Failed to decode token");
    }
  };

  const logout = () => {
    clearTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, isLoading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
