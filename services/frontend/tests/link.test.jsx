import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test } from "vitest";

import { link, linksPage, mockApi, renderApp, signedIn } from "./helpers.jsx";

beforeEach(signedIn);

function stats(days) {
  return {
    link_id: 1,
    days,
    total: 40,
    by_day: [
      { day: "2026-12-23", clicks: 0 },
      { day: "2026-12-24", clicks: 12 },
    ],
    devices: [{ name: "Smartphone", clicks: 9 }, { name: "Computer", clicks: 3 }],
    browsers: [{ name: "Safari", clicks: 12 }],
    referrers: [{ name: null, clicks: 7 }, { name: "google.com", clicks: 5 }],
  };
}

function routes(changes = {}) {
  return {
    "GET /api/links/1": () => [200, { link: link() }],
    "GET /api/links/1/qr": () => [200, new Blob(["png"])],
    "GET /api/analytics/links/1": ({ path }) => [200, stats(Number(path.split("days=")[1]))],
    ...changes,
  };
}

test("statistiche del link e cambio di periodo", async () => {
  const requests = mockApi(routes());
  renderApp("/link/1");
  expect(await screen.findByText(/negli ultimi 30 giorni/)).toBeTruthy();
  expect(screen.getByText("40 click dalla creazione del link")).toBeTruthy();
  expect(screen.getByText("Accesso diretto")).toBeTruthy();
  expect(screen.getByText("giovedì 24 dicembre").closest("tr").textContent).toContain("12");
  expect(await screen.findByRole("img", { name: /Codice QR/ })).toBeTruthy();

  await userEvent.click(screen.getByRole("button", { name: "7 giorni" }));
  expect(await screen.findByText(/negli ultimi 7 giorni/)).toBeTruthy();
  expect(requests.at(-1).path).toBe("/api/analytics/links/1?days=7");
});

test("il link breve e la destinazione si aprono in una nuova scheda", async () => {
  mockApi(routes());
  renderApp("/link/1");
  const names = [/localhost:8080\/r\/tesi/, /www\.unict\.it/];
  for (const name of names) {
    expect((await screen.findByRole("link", { name })).target).toBe("_blank");
  }
  expect(screen.getByRole("link", { name: "← Tutti i link" }).target).toBe("");
});

test("si inviano solo i campi modificati", async () => {
  const expired = link({ expires_at: "2020-01-01T00:00:00+00:00" });
  const requests = mockApi(
    routes({
      "GET /api/links/1": () => [200, { link: expired }],
      "PATCH /api/links/1": ({ body }) => [200, { link: { ...expired, ...body } }],
    }),
  );
  renderApp("/link/1");
  const input = await screen.findByLabelText("Indirizzo di destinazione");
  await userEvent.clear(input);
  await userEvent.type(input, "https://example.com/nuovo");
  await userEvent.click(screen.getByRole("button", { name: "Salva" }));
  expect(await screen.findByText("Modifiche salvate")).toBeTruthy();
  const patch = requests.find((request) => request.method === "PATCH");
  expect(patch.body).toEqual({ url: "https://example.com/nuovo" });
});

test("l'eliminazione chiede conferma e torna all'elenco", async () => {
  const requests = mockApi(
    routes({ "DELETE /api/links/1": () => [204], "GET /api/links": () => linksPage([]) }),
  );
  renderApp("/link/1");
  await userEvent.click(await screen.findByRole("button", { name: "Elimina link" }));
  expect(requests.some((request) => request.method === "DELETE")).toBe(false);
  await userEvent.click(screen.getByRole("button", { name: "Elimina" }));
  await waitFor(() => expect(screen.getByRole("heading", { name: "I tuoi link" })).toBeTruthy());
  expect(requests.some((request) => request.method === "DELETE")).toBe(true);
});

test("un link inesistente mostra un messaggio", async () => {
  mockApi({});
  renderApp("/link/99");
  expect((await screen.findByRole("alert")).textContent).toBe("Questo link non esiste");
});

test("senza analytics-service il link si può comunque modificare", async () => {
  mockApi(routes({ "GET /api/analytics/links/1": () => [502, null] }));
  renderApp("/link/1");
  expect((await screen.findByRole("alert")).textContent).toContain("Statistiche non aggiornate");
  expect(screen.getByRole("button", { name: "Salva" })).toBeTruthy();
});
