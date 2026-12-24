import { useRef, useState } from "react";
import { useNavigate } from "react-router";

import { useAuth } from "../auth.jsx";
import { fromInputValue, toInputValue, withScheme } from "../format.js";

export function LinkSettings({ link, onChanged }) {
  const { request } = useAuth();
  const navigate = useNavigate();
  const dialog = useRef(null);
  const [url, setUrl] = useState(link.url);
  const [expiry, setExpiry] = useState(toInputValue(link.expires_at));
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const path = `/api/links/${link.id}`;

  async function run(action) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await action();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  function save(event) {
    event.preventDefault();
    run(async () => {
      const body = {};
      if (withScheme(url) !== link.url) body.url = withScheme(url);
      // La scadenza si invia solo se è cambiata: una già passata non sarebbe accettata.
      if (expiry !== toInputValue(link.expires_at)) body.expires_at = fromInputValue(expiry);
      if (Object.keys(body).length > 0) {
        const updated = await request(path, { method: "PATCH", body });
        setUrl(updated.link.url);
        onChanged();
      }
      setMessage("Modifiche salvate");
    });
  }

  function remove() {
    dialog.current.close();
    run(async () => {
      await request(path, { method: "DELETE" });
      navigate("/");
    });
  }

  return (
    <section aria-labelledby="settings-title">
      <h2 id="settings-title">Modifica</h2>
      <form onSubmit={save}>
        <label>
          Indirizzo di destinazione
          <input
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            inputMode="url"
            autoCapitalize="none"
            required
          />
        </label>
        <label>
          Scadenza (vuota: nessuna)
          <input type="datetime-local" value={expiry} onChange={(event) => setExpiry(event.target.value)} />
        </label>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        {message && <p role="status">{message}</p>}
        <div className="buttons">
          <button type="submit" disabled={busy}>
            Salva
          </button>
          <button type="button" className="danger" disabled={busy} onClick={() => dialog.current.showModal()}>
            Elimina link
          </button>
        </div>
      </form>

      <dialog ref={dialog} aria-labelledby="delete-title">
        <h2 id="delete-title">Eliminare questo link?</h2>
        <p>
          Chi apre <strong>{link.slug}</strong> vedrà una pagina di errore. L'operazione non si può annullare.
        </p>
        <div className="buttons">
          <button type="button" className="danger" onClick={remove}>
            Elimina
          </button>
          <button type="button" className="quiet" onClick={() => dialog.current.close()}>
            Annulla
          </button>
        </div>
      </dialog>
    </section>
  );
}
