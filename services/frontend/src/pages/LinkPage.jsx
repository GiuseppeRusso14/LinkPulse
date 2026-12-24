import { Link, useParams } from "react-router";

import { CopyButton } from "../components/CopyButton.jsx";
import { ExpiryText } from "../components/ExpiryText.jsx";
import { ExternalLink } from "../components/ExternalLink.jsx";
import { LinkSettings } from "../components/LinkSettings.jsx";
import { LinkStats } from "../components/LinkStats.jsx";
import { QrCode } from "../components/QrCode.jsx";
import { formatDateTime, withoutScheme } from "../format.js";
import { useData } from "../useData.js";

export default function LinkPage() {
  const { id } = useParams();
  // La chiave ricrea la pagina quando si passa da un link a un altro.
  return <LinkDetails key={id} id={id} />;
}

function LinkDetails({ id }) {
  const { data, error, reload } = useData(`/api/links/${encodeURIComponent(id)}`);
  const link = data?.link;

  return (
    <>
      <p>
        <Link to="/">← Tutti i link</Link>
      </p>
      {error && (
        <p role="alert" className="error">
          {error.status === 404 ? "Questo link non esiste" : error.message}
        </p>
      )}
      {!link && !error && <p className="muted">Caricamento…</p>}
      {link && (
        <>
          <title>{`${link.slug} - LinkPulse`}</title>
          <div className="heading">
            <h1>
              <ExternalLink href={link.short_url}>{withoutScheme(link.short_url)}</ExternalLink>
            </h1>
            <CopyButton text={link.short_url} />
          </div>
          <p className="destination">
            Porta a <ExternalLink href={link.url}>{link.url}</ExternalLink>
          </p>
          <p className="muted small">
            Creato il {formatDateTime(link.created_at)} · <ExpiryText expiresAt={link.expires_at} />
          </p>
          <LinkStats linkId={link.id} />
          <div className="columns">
            <LinkSettings link={link} onChanged={reload} />
            <QrCode link={link} />
          </div>
        </>
      )}
    </>
  );
}
