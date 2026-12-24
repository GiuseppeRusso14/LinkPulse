import { useState } from "react";
import { Link, Navigate, useLocation } from "react-router";

import { useAuth } from "../auth.jsx";

const TEXTS = {
  login: {
    title: "Accedi",
    action: "Accedi",
    question: "Non hai un account?",
    other: { to: "/registrati", label: "Registrati" },
  },
  register: {
    title: "Crea un account",
    action: "Registrati",
    question: "Hai già un account?",
    other: { to: "/accedi", label: "Accedi" },
  },
};

export function AuthPage({ mode }) {
  const { session, notice, signIn } = useAuth();
  const { state } = useLocation();
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const text = TEXTS[mode];

  if (session) return <Navigate to={state?.from ?? "/"} replace />;

  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await signIn(mode, form.get("email"), form.get("password"));
    } catch (failure) {
      setError(failure.message);
      setBusy(false);
    }
  }

  return (
    <main className="auth">
      <title>{`${text.title} - LinkPulse`}</title>
      <p className="brand">
        <img src="/logo.svg" alt="" width="36" height="36" />
        LinkPulse
      </p>
      <h1>{text.title}</h1>
      {notice && !error && <p role="status">{notice}</p>}
      <form onSubmit={submit}>
        <label>
          Email
          <input type="email" name="email" autoComplete="email" required />
        </label>
        <label>
          Password
          <input
            type="password"
            name="password"
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            minLength={mode === "register" ? 8 : undefined}
            maxLength={128}
            aria-describedby={mode === "register" ? "password-hint" : undefined}
            required
          />
        </label>
        {mode === "register" && (
          <p id="password-hint" className="muted small">
            Almeno 8 caratteri
          </p>
        )}
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <button type="submit" disabled={busy}>
          {text.action}
        </button>
      </form>
      <p>
        {text.question}{" "}
        <Link to={text.other.to} state={state}>
          {text.other.label}
        </Link>
      </p>
    </main>
  );
}
