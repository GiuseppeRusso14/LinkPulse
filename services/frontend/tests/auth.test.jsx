import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";

import { linksPage, mockApi, renderApp, signedIn } from "./helpers.jsx";

async function fillAndSubmit(button) {
  await userEvent.type(screen.getByLabelText("Email"), "mario@example.com");
  await userEvent.type(screen.getByLabelText("Password"), "password-di-prova");
  await userEvent.click(screen.getByRole("button", { name: button }));
}

test("chi non ha fatto l'accesso viene portato al login e poi ai propri link", async () => {
  const requests = mockApi({
    "POST /api/auth/login": () => [200, { token: "abc", user: { email: "mario@example.com" } }],
    "GET /api/links": () => linksPage([]),
  });
  renderApp("/");
  await fillAndSubmit("Accedi");
  expect(await screen.findByText("Non hai ancora creato nessun link.")).toBeTruthy();
  expect(requests.at(-1).headers.Authorization).toBe("Bearer abc");
});

test("un login errato mostra il messaggio del servizio", async () => {
  mockApi({ "POST /api/auth/login": () => [401, { error: "Email o password errate" }] });
  renderApp("/accedi");
  await fillAndSubmit("Accedi");
  expect((await screen.findByRole("alert")).textContent).toBe("Email o password errate");
});

test("la registrazione fa accedere subito", async () => {
  mockApi({
    "POST /api/auth/register": () => [201, { token: "abc", user: { email: "mario@example.com" } }],
    "GET /api/links": () => linksPage([]),
  });
  renderApp("/registrati");
  await fillAndSubmit("Registrati");
  expect(await screen.findByRole("heading", { name: "I tuoi link" })).toBeTruthy();
});

test("con il token scaduto si torna al login", async () => {
  signedIn();
  mockApi({ "GET /api/links": () => [401, { error: "Token non valido o scaduto" }] });
  renderApp("/");
  expect(await screen.findByText("La sessione è scaduta, accedi di nuovo")).toBeTruthy();
  expect(localStorage.getItem("linkpulse.session")).toBeNull();
});

test("l'uscita cancella la sessione", async () => {
  signedIn();
  mockApi({ "GET /api/links": () => linksPage([]) });
  renderApp("/");
  await userEvent.click(await screen.findByRole("button", { name: "Esci" }));
  expect(screen.getByRole("heading", { name: "Accedi" })).toBeTruthy();
  expect(localStorage.getItem("linkpulse.session")).toBeNull();
});
