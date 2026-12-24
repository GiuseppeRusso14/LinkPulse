import { useState } from "react";

import { useAuth } from "../auth.jsx";
import { fromInputValue, withScheme } from "../format.js";
import { CopyButton } from "./CopyButton.jsx";
import { ExternalLink } from "./ExternalLink.jsx";

export function NewLinkForm({ onCreated }) {
  const { request } = useAuth();
  const [created, setCreated] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    const body = {
      url: withScheme(fields.get("url")),
      expires_at: fromInputValue(fields.get("expires_at")),
    };
    const slug = fields.get("slug").trim();
    if (slug) body.slug = slug;

    setBusy(true);
    setError(null);
    setCreated(null);
    try {
      const { link } = await request("/api/links", { method: "POST", body });
      setCreated(link);
      form.reset();
      onCreated(link);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="new-link" onSubmit={submit} aria-labelledby="new-link-title">
      <h2 id="new-link-title">Nuovo link</h2>
      <label className="wide">
        Indirizzo da accorciare
        <input name="url" inputMode="url" autoCapitalize="none" placeholder="https://" required />
      </label>
      <label>
        Nome del link (facoltativo)
        <input
          name="slug"
          autoCapitalize="none"
          pattern="[A-Za-z0-9_\-]{3,50}"
          title="Da 3 a 50 caratteri: lettere, cifre, trattini"
          placeholder="casuale"
        />
      </label>
      <label>
        Scadenza (facoltativa)
        <input name="expires_at" type="datetime-local" />
      </label>
      <button type="submit" disabled={busy}>
        Crea link
      </button>
      {error && (
        <p role="alert" className="error wide">
          {error}
        </p>
      )}
      {created && (
        <p role="status" className="wide">
          Link creato: <ExternalLink href={created.short_url}>{created.short_url}</ExternalLink>{" "}
          <CopyButton text={created.short_url} />
        </p>
      )}
    </form>
  );
}
