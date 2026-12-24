import { useEffect, useState } from "react";

import { useAuth } from "../auth.jsx";

/** L'immagine richiede il token, quindi si scarica con fetch e non con un semplice <img src>. */
export function QrCode({ link }) {
  const { request } = useAuth();
  const [source, setSource] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    let objectUrl;
    request(`/api/links/${link.id}/qr`, { signal: controller.signal, as: "blob" })
      .then((image) => {
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(image);
        setSource(objectUrl);
        setError(null);
      })
      .catch((failure) => {
        if (!controller.signal.aborted) setError(failure.message);
      });
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [link.id, request]);

  return (
    <section aria-labelledby="qr-title">
      <h2 id="qr-title">Codice QR</h2>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {source && (
        <>
          <img src={source} alt={`Codice QR di ${link.short_url}`} width="180" height="180" className="qr" />
          <p>
            <a href={source} download={`qr-${link.slug}.png`}>
              Scarica immagine
            </a>
          </p>
        </>
      )}
    </section>
  );
}
