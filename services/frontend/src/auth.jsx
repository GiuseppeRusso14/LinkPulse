import { createContext, useCallback, useContext, useMemo, useState } from "react";

import { api } from "./api.js";

const STORAGE_KEY = "linkpulse.session";
const AuthContext = createContext(null);

function readSession() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY));
  } catch {
    return null;
  }
}

/** Conserva la sessione (token ed email) e la rende disponibile a tutte le pagine. */
export function AuthProvider({ children }) {
  const [session, setSession] = useState(readSession);
  const [notice, setNotice] = useState(null);
  const token = session?.token;

  // mode: "login" oppure "register"; entrambi restituiscono utente e token.
  const signIn = useCallback(async (mode, email, password) => {
    const data = await api(`/api/auth/${mode}`, { method: "POST", body: { email, password } });
    const next = { token: data.token, email: data.user.email };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    setNotice(null);
    setSession(next);
  }, []);

  const signOut = useCallback((message = null) => {
    localStorage.removeItem(STORAGE_KEY);
    setNotice(message);
    setSession(null);
  }, []);

  /** Come api(), ma con il token; se è scaduto riporta alla pagina di accesso. */
  const request = useCallback(
    async (path, options) => {
      try {
        return await api(path, { ...options, token });
      } catch (error) {
        if (error.status === 401) signOut("La sessione è scaduta, accedi di nuovo");
        throw error;
      }
    },
    [token, signOut],
  );

  const value = useMemo(
    () => ({ session, notice, signIn, signOut, request }),
    [session, notice, signIn, signOut, request],
  );
  return <AuthContext value={value}>{children}</AuthContext>;
}

export const useAuth = () => useContext(AuthContext);
