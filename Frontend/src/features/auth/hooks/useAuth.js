import { useEffect, useState } from "react";
import { authApi } from "../services/auth.api";
import { useAuthContext } from "../auth.context";

/**
 * Manages authenticated user session, token persistence, login, and logout.
 * Used by AuthProvider and exposed cleanly via useAuth().
 */
export function useAuthProviderState() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      setLoading(false);
      return;
    }

    authApi.me()
      .then((res) => setUser(res.data))
      .catch(() => localStorage.removeItem("token"))
      .finally(() => setLoading(false));
  }, []);

  const login = async (credentials) => {
    const res = await authApi.login(credentials);
    localStorage.setItem("token", res.data.access_token);
    const me = await authApi.me();
    setUser(me.data);
    return me.data;
  };

  const register = async (payload) => {
    const res = await authApi.register(payload);
    return res.data;
  };

  const logout = () => {
    localStorage.removeItem("token");
    setUser(null);
  };

  return { user, loading, login, register, logout };
}

export function useAuth() {
  return useAuthContext();
}
