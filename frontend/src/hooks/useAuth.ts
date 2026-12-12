import { createContext, useContext } from "react";
import { User } from "../types";

// What login returns; /api/auth/me adds status.
export type SessionUser = Pick<User, "id" | "email" | "role"> & { mustChangePassword?: boolean };

export interface Auth {
  user: SessionUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  changePassword: (current: string, next: string) => Promise<void>;
}

export const AuthContext = createContext<Auth | null>(null);

export function useAuth(): Auth {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth must be used inside AuthProvider");
  return auth;
}
