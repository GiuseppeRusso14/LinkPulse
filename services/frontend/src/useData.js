import { useCallback, useEffect, useState } from "react";

import { useAuth } from "./auth.jsx";

/**
 * Legge dati da un'API. Durante un nuovo caricamento restano visibili quelli precedenti.
 * Con path nullo non fa nulla; refreshEvery (ms) ripete la lettura a intervalli regolari.
 */
export function useData(path, { refreshEvery } = {}) {
  const { request } = useAuth();
  const [state, setState] = useState({ data: null, error: null });
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((current) => current + 1), []);

  useEffect(() => {
    if (!path) return undefined;
    const controller = new AbortController();
    request(path, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) setState({ data, error: null });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setState((previous) => ({ ...previous, error }));
      });
    return () => controller.abort();
  }, [path, request, version]);

  useEffect(() => {
    if (!refreshEvery) return undefined;
    const timer = setInterval(() => {
      if (!document.hidden) reload();
    }, refreshEvery);
    return () => clearInterval(timer);
  }, [refreshEvery, reload]);

  return { ...state, reload };
}
