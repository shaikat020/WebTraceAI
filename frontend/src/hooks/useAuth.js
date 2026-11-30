import { useCallback, useEffect, useState } from "react";
import {
  TOKEN_STORAGE_KEY,
  USER_STORAGE_KEY,
  getCurrentUser,
  getStoredToken,
  loginUser,
  registerUser,
} from "../services/api";

function getSavedUser() {
  try {
    const raw = window.localStorage.getItem(USER_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function useAuth() {
  const [user, setUser] = useState(getSavedUser);
  const [token, setToken] = useState(getStoredToken);
  const [checkingSession, setCheckingSession] = useState(Boolean(getStoredToken()));

  const persistSession = useCallback((nextToken, nextUser) => {
    setToken(nextToken);
    setUser(nextUser);
    try {
      if (nextToken && nextUser) {
        window.localStorage.setItem(TOKEN_STORAGE_KEY, nextToken);
        window.localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(nextUser));
      } else {
        window.localStorage.removeItem(TOKEN_STORAGE_KEY);
        window.localStorage.removeItem(USER_STORAGE_KEY);
      }
    } catch {
      // Ignore storage errors
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function verifySession() {
      const currentToken = getStoredToken();
      if (!currentToken) {
        setCheckingSession(false);
        return;
      }
      try {
        const freshUser = await getCurrentUser();
        if (active) {
          persistSession(currentToken, freshUser);
        }
      } catch (err) {
        if (active && err?.response?.status === 401) {
          persistSession("", null);
        }
      } finally {
        if (active) setCheckingSession(false);
      }
    }
    verifySession();
    return () => {
      active = false;
    };
  }, [persistSession]);

  const register = useCallback(async ({ name, email, username, password, confirm_password }) => {
    return registerUser({ name, email, username, password, confirm_password });
  }, []);

  const login = useCallback(
    async ({ email, password }) => {
      const data = await loginUser({ email, password });
      persistSession(data.access_token, data.user);
      return data.user;
    },
    [persistSession]
  );

  const logout = useCallback(() => {
    persistSession("", null);
  }, [persistSession]);

  return {
    user,
    token,
    isAuthenticated: Boolean(token && user),
    checkingSession,
    register,
    login,
    logout,
  };
}
