// Chiamate alle API dei microservizi. Il browser usa sempre lo stesso indirizzo:
// è l'Ingress a smistare le richieste in base al percorso.

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

const UNAVAILABLE = "Servizio non disponibile, riprova tra poco";

export async function api(path, { method = "GET", body, token, signal, as = "json" } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      signal,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError(0, "Connessione non riuscita, controlla la rete");
  }

  if (!response.ok) {
    // I servizi spiegano gli errori della richiesta (4xx) in italiano, nel campo "error".
    const data = await response.json().catch(() => null);
    const explained = response.status < 500 && data?.error;
    throw new ApiError(response.status, explained || UNAVAILABLE);
  }
  if (response.status === 204) return null;
  return as === "blob" ? response.blob() : response.json();
}
