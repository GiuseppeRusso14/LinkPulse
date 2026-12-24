const number = new Intl.NumberFormat("it-IT");
const dateTime = new Intl.DateTimeFormat("it-IT", { dateStyle: "medium", timeStyle: "short" });
const shortDay = new Intl.DateTimeFormat("it-IT", { day: "numeric", month: "short" });
const longDay = new Intl.DateTimeFormat("it-IT", { weekday: "long", day: "numeric", month: "long" });

export const formatNumber = (value) => number.format(value);
export const formatDateTime = (iso) => dateTime.format(new Date(iso));

// I giorni arrivano come "2026-12-24": senza l'ora sarebbero letti in UTC.
const localDay = (day) => new Date(`${day}T00:00`);
export const formatShortDay = (day) => shortDay.format(localDay(day));
export const formatLongDay = (day) => longDay.format(localDay(day));

export const formatClicks = (value) => `${formatNumber(value)} click`;

export const isExpired = (iso) => iso !== null && new Date(iso) <= new Date();

/** Da data ISO al formato richiesto da <input type="datetime-local">, in ora locale. */
export function toInputValue(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  return new Date(date - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}

export const fromInputValue = (value) => (value ? new Date(value).toISOString() : null);

/** "www.unict.it" diventa "https://www.unict.it"; il controllo vero lo fa links-service. */
export function withScheme(address) {
  const text = address.trim();
  return !text || /^https?:\/\//i.test(text) ? text : `https://${text}`;
}

export const withoutScheme = (address) => address.replace(/^https?:\/\//i, "");
