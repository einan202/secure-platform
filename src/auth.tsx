import { ReactNode, useEffect, useState } from "react";
import * as api from "./api";
import { User } from "./types";
import { AuthContext } from "./useAuth";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(api.hasToken);

  useEffect(() => {
    api.setUnauthorizedHandler(() => setUser(null));
    if (!api.hasToken()) return;
    api.getMe()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => setUser(await api.login(email, password));
  const logout = async () => {
    // The local session ends even if the server cannot be reached.
    await api.logout().catch(() => {});
    setUser(null);
  };

  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
}
