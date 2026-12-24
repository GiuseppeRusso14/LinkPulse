/**
 * Link che porta fuori dall'applicazione: si apre in una nuova scheda.
 * noopener impedisce alla pagina aperta di controllare questa; non si usa noreferrer,
 * altrimenti il click risulterebbe senza provenienza nelle statistiche.
 */
export function ExternalLink({ href, children }) {
  return (
    <a href={href} target="_blank" rel="noopener">
      {children}
      <span className="sr-only"> (si apre in una nuova scheda)</span>
    </a>
  );
}
