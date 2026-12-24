import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { vi } from "vitest";

import { App } from "../src/App.jsx";
import { AuthProvider } from "../src/auth.jsx";

/**
 * Sostituisce le API: routes associa "METODO /percorso" (senza parametri) a una funzione
 * che riceve la richiesta e restituisce [stato, dati]. Restituisce le richieste ricevute.
 */
export function mockApi(routes) {
  const requests = [];
  vi.stubGlobal("fetch", async (path, { method, body, headers }) => {
    const request = { method, path, headers, body: body && JSON.parse(body) };
    requests.push(request);
    const handler = routes[`${method} ${path.split("?")[0]}`];
    const [status, data] = handler ? handler(request) : [404, { error: "Non trovato" }];
    if (data instanceof Blob) return new Response(data, { status });
    return new Response(status === 204 ? null : JSON.stringify(data), { status });
  });
  return requests;
}

export function signedIn() {
  localStorage.setItem("linkpulse.session", JSON.stringify({ token: "token-di-prova", email: "mario@example.com" }));
}

export function renderApp(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  );
}

export function link(changes = {}) {
  return {
    id: 1,
    slug: "tesi",
    short_url: "http://localhost:8080/r/tesi",
    url: "https://www.unict.it/",
    expires_at: null,
    created_at: "2026-12-24T10:00:00+00:00",
    ...changes,
  };
}

export const linksPage = (links, total = links.length) => [200, { links, total, page: 1, page_size: 20 }];
