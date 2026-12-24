import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test } from "vitest";

import { link, linksPage, mockApi, renderApp, signedIn } from "./helpers.jsx";

beforeEach(signedIn);

const row = async (name) => (await screen.findByRole("link", { name })).closest("tr");

test("l'elenco mostra i link con i click ricevuti", async () => {
  mockApi({
    "GET /api/links": () => linksPage([link(), link({ id: 2, slug: "due", short_url: "http://localhost:8080/r/due" })]),
    "GET /api/analytics/totals": () => [200, { totals: [{ link_id: 1, clicks: 1234 }, { link_id: 2, clicks: 0 }] }],
  });
  renderApp();
  await screen.findByText(/^1\.?234$/);
  expect((await row("due")).textContent).toContain("0");
});

test("senza analytics-service l'elenco si vede lo stesso", async () => {
  mockApi({
    "GET /api/links": () => linksPage([link()]),
    "GET /api/analytics/totals": () => [503, { error: "Servizio momentaneamente non disponibile" }],
  });
  renderApp();
  expect((await row("tesi")).textContent).toContain("–");
});

test("creazione di un link con nome e scadenza", async () => {
  const links = [];
  const requests = mockApi({
    "GET /api/links": () => linksPage(links),
    "GET /api/analytics/totals": () => [200, { totals: [] }],
    "POST /api/links": ({ body }) => {
      links.push(link({ slug: body.slug }));
      return [201, { link: links[0] }];
    },
  });
  renderApp();
  await userEvent.type(await screen.findByLabelText("Indirizzo da accorciare"), "www.unict.it");
  await userEvent.type(screen.getByLabelText("Nome del link (facoltativo)"), "tesi");
  await userEvent.type(screen.getByLabelText("Scadenza (facoltativa)"), "2099-01-31T12:30");
  await userEvent.click(screen.getByRole("button", { name: "Crea link" }));

  expect(await screen.findByText(/Link creato/)).toBeTruthy();
  expect(await row("tesi")).toBeTruthy();
  expect(requests.find((request) => request.method === "POST").body).toEqual({
    url: "https://www.unict.it",
    slug: "tesi",
    expires_at: new Date("2099-01-31T12:30").toISOString(),
  });
});

test("un nome già in uso viene segnalato", async () => {
  mockApi({
    "GET /api/links": () => linksPage([]),
    "POST /api/links": () => [409, { error: "Questo nome è già in uso" }],
  });
  renderApp();
  await userEvent.type(await screen.findByLabelText("Indirizzo da accorciare"), "https://example.com");
  await userEvent.click(screen.getByRole("button", { name: "Crea link" }));
  expect((await screen.findByRole("alert")).textContent).toBe("Questo nome è già in uso");
});

test("un link scaduto è indicato come tale", async () => {
  mockApi({ "GET /api/links": () => linksPage([link({ expires_at: "2020-01-01T00:00:00+00:00" })]) });
  renderApp();
  expect(await screen.findByText(/Scaduto il/)).toBeTruthy();
});
