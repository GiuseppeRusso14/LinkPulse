import { Link, useSearchParams } from "react-router";

import { CopyButton } from "../components/CopyButton.jsx";
import { ExpiryText } from "../components/ExpiryText.jsx";
import { NewLinkForm } from "../components/NewLinkForm.jsx";
import { formatNumber, withoutScheme } from "../format.js";
import { useData } from "../useData.js";

export function LinksPage() {
  const [params, setParams] = useSearchParams();
  const page = Math.max(1, Number.parseInt(params.get("page"), 10) || 1);
  const { data, error, reload } = useData(`/api/links?page=${page}`);

  // I click arrivano da un altro servizio: se non risponde, l'elenco si vede lo stesso.
  const ids = data?.links.map((link) => link.id).join(",");
  const totals = useData(ids ? `/api/analytics/totals?ids=${ids}` : null);
  const clicks = new Map(totals.data?.totals.map((row) => [row.link_id, row.clicks]));

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  function showNewLink() {
    if (page === 1) reload();
    else setParams({});
  }

  return (
    <>
      <title>I tuoi link - LinkPulse</title>
      <h1>I tuoi link</h1>
      <NewLinkForm onCreated={showNewLink} />

      {error && (
        <p role="alert" className="error">
          {error.message}{" "}
          <button type="button" className="quiet" onClick={reload}>
            Riprova
          </button>
        </p>
      )}
      {!data && !error && <p className="muted">Caricamento…</p>}
      {data?.total === 0 && <p>Non hai ancora creato nessun link.</p>}

      {data?.links.length > 0 && (
        <table className="links">
          <thead>
            <tr>
              <th scope="col">Link</th>
              <th scope="col" className="number">
                Click
              </th>
              <th scope="col">
                <span className="sr-only">Azioni</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {data.links.map((link) => (
              <tr key={link.id}>
                <td>
                  <Link to={`/link/${link.id}`} className="short">
                    {link.slug}
                  </Link>
                  <span className="target" title={link.url}>
                    {withoutScheme(link.url)}
                  </span>
                  {link.expires_at && (
                    <span className="muted small">
                      <ExpiryText expiresAt={link.expires_at} />
                    </span>
                  )}
                </td>
                <td className="number">
                  {clicks.has(link.id) ? formatNumber(clicks.get(link.id)) : "–"}
                </td>
                <td className="actions">
                  <CopyButton text={link.short_url} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {(pages > 1 || page > 1) && (
        <nav className="pages" aria-label="Pagine">
          <button type="button" className="quiet" disabled={page <= 1} onClick={() => setParams({ page: Math.min(page - 1, pages) })}>
            Precedente
          </button>
          <span>
            Pagina {page} di {pages}
          </span>
          <button type="button" className="quiet" disabled={page >= pages} onClick={() => setParams({ page: page + 1 })}>
            Successiva
          </button>
        </nav>
      )}
    </>
  );
}
