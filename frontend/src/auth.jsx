/* Контекст авторизации: текущий студент, вход/регистрация/выход, обновление профиля. */
import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api, getTokens, setTokens, clearTokens } from "./api";

const AuthCtx = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  // При старте, если есть токены, подтягиваем профиль.
  useEffect(() => {
    let alive = true;
    (async () => {
      if (getTokens()?.access) {
        try {
          const me = await api.me();
          if (alive) setUser(me);
        } catch {
          clearTokens();
        }
      }
      if (alive) setReady(true);
    })();
    return () => {
      alive = false;
    };
  }, []);

  const login = useCallback(async (username, password) => {
    const tokens = await api.login(username, password);
    setTokens(tokens);
    const me = await api.me();
    setUser(me);
    return me;
  }, []);

  const register = useCallback(async (form) => {
    const res = await api.register(form);
    setTokens(res.tokens);
    setUser(res.user);
    return res.user;
  }, []);

  const logout = useCallback(() => {
    clearTokens();
    setUser(null);
  }, []);

  // Перечитать профиль (после теста/урока/тренажёра).
  const reload = useCallback(async () => {
    try {
      const me = await api.me();
      setUser(me);
      return me;
    } catch {
      return null;
    }
  }, []);

  return (
    <AuthCtx.Provider value={{ user, ready, login, register, logout, reload, setUser }}>
      {children}
    </AuthCtx.Provider>
  );
}

export const useAuth = () => useContext(AuthCtx);
