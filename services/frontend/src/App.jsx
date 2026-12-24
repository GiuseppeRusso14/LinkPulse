import { lazy, Suspense } from "react";
import { Link, Navigate, Outlet, Route, Routes, useLocation } from "react-router";

import { useAuth } from "./auth.jsx";
import { AuthPage } from "./pages/AuthPage.jsx";
import { LinksPage } from "./pages/LinksPage.jsx";

// La libreria dei grafici è pesante: si scarica solo quando si aprono le statistiche.
const LinkPage = lazy(() => import("./pages/LinkPage.jsx"));

function PrivateLayout() {
  const { session, signOut } = useAuth();
  const location = useLocation();
  if (!session) {
    return <Navigate to="/accedi" replace state={{ from: location.pathname }} />;
  }
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          <img src="/logo.svg" alt="" width="28" height="28" />
          LinkPulse
        </Link>
        <span className="account">{session.email}</span>
        <button type="button" className="quiet" onClick={() => signOut()}>
          Esci
        </button>
      </header>
      <main>
        <Suspense fallback={<p className="muted">Caricamento…</p>}>
          <Outlet />
        </Suspense>
      </main>
    </>
  );
}

function NotFound() {
  return (
    <>
      <h1>Pagina non trovata</h1>
      <p>
        <Link to="/">Torna ai tuoi link</Link>
      </p>
    </>
  );
}

export function App() {
  return (
    <Routes>
      <Route path="/accedi" element={<AuthPage key="login" mode="login" />} />
      <Route path="/registrati" element={<AuthPage key="register" mode="register" />} />
      <Route element={<PrivateLayout />}>
        <Route index element={<LinksPage />} />
        <Route path="/link/:id" element={<LinkPage />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
