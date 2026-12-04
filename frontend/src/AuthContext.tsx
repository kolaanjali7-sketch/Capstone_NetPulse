import { createContext, useCallback, useContext, useMemo, useRef, useState } from "react";
import { apiRequest } from "./services/api";
import { DeviceService } from "./services/deviceService";

export interface UserProfile {
  id: number;
  username: string;
  role: "admin" | "viewer";
  is_active: boolean;
  created_at: string;
}

interface AuthValue {
  user: UserProfile | null;
  api: DeviceService | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<{ token: string; user: UserProfile; generation: number } | null>(null);
  const generation = useRef(0);
  const logout = useCallback(() => {
    generation.current += 1;
    setSession(null);
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    const attempt = ++generation.current;
    const result = await apiRequest<{ access_token: string }>("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const user = await apiRequest<UserProfile>("/auth/me", {}, result.access_token);
    if (attempt === generation.current) {
      setSession({ token: result.access_token, user, generation: attempt });
    }
  }, []);

  const api = useMemo(() => session ? new DeviceService(session.token, () => {
    if (generation.current === session.generation) logout();
  }) : null, [session, logout]);

  return <AuthContext.Provider value={{ user: session?.user ?? null, api, login, logout }}>
    {children}
  </AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error("AuthProvider is missing");
  return value;
}
