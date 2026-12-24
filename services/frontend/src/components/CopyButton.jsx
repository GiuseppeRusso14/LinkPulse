import { useEffect, useState } from "react";

async function copy(text) {
  // L'API degli appunti esiste solo su https o localhost; altrove si usa il metodo precedente.
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(text);
    return;
  }
  const area = document.createElement("textarea");
  area.value = text;
  area.style.position = "fixed";
  document.body.append(area);
  area.select();
  const done = document.execCommand("copy");
  area.remove();
  if (!done) throw new Error("copia non riuscita");
}

export function CopyButton({ text }) {
  const [label, setLabel] = useState("Copia");

  useEffect(() => {
    if (label === "Copia") return undefined;
    const timer = setTimeout(() => setLabel("Copia"), 2000);
    return () => clearTimeout(timer);
  }, [label]);

  return (
    <button
      type="button"
      className="quiet"
      aria-live="polite"
      onClick={() =>
        copy(text).then(
          () => setLabel("Copiato"),
          () => setLabel("Non riuscito"),
        )
      }
    >
      {label}
    </button>
  );
}
