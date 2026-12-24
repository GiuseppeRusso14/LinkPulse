import { formatDateTime, isExpired } from "../format.js";

export function ExpiryText({ expiresAt }) {
  if (!expiresAt) return "Nessuna scadenza";
  if (isExpired(expiresAt)) {
    return <span className="expired">Scaduto il {formatDateTime(expiresAt)}</span>;
  }
  return `Scade il ${formatDateTime(expiresAt)}`;
}
