import { useState } from "react";

import { formatClicks, formatLongDay, formatNumber } from "../format.js";
import { useData } from "../useData.js";
import { DayChart } from "./DayChart.jsx";

const PERIODS = [7, 30, 90];
const REFRESH_MS = 10_000;

export function LinkStats({ linkId }) {
  const [days, setDays] = useState(30);
  const { data, error } = useData(`/api/analytics/links/${linkId}?days=${days}`, {
    refreshEvery: REFRESH_MS,
  });
  const inPeriod = data?.by_day.reduce((sum, row) => sum + row.clicks, 0);

  return (
    <section aria-labelledby="stats-title">
      <div className="section-head">
        <h2 id="stats-title">Statistiche</h2>
        <div className="periods" role="group" aria-label="Periodo">
          {PERIODS.map((value) => (
            <button key={value} type="button" aria-pressed={value === days} onClick={() => setDays(value)}>
              {value} giorni
            </button>
          ))}
        </div>
      </div>

      {error && (
        <p role="alert" className="error">
          Statistiche non aggiornate: {error.message}
        </p>
      )}
      {!data && !error && <p className="muted">Caricamento…</p>}
      {data && (
        // Mentre arriva il nuovo periodo resta visibile, attenuato, quello precedente.
        <div className={data.days === days ? undefined : "stale"}>
          <p className="figure">
            <strong>{formatNumber(inPeriod)}</strong> click negli ultimi {data.days} giorni
          </p>
          <p className="muted small">{formatClicks(data.total)} dalla creazione del link</p>

          {inPeriod === 0 ? (
            <p>Nessun click in questo periodo.</p>
          ) : (
            <>
              <DayChart rows={data.by_day} />
              <details>
                <summary>Mostra i dati in tabella</summary>
                <DayTable rows={data.by_day} />
              </details>
              <div className="breakdowns">
                <Breakdown title="Provenienza" rows={data.referrers} total={inPeriod} unnamed="Accesso diretto" />
                <Breakdown title="Dispositivi" rows={data.devices} total={inPeriod} />
                <Breakdown title="Browser" rows={data.browsers} total={inPeriod} />
              </div>
            </>
          )}
        </div>
      )}
    </section>
  );
}

function DayTable({ rows }) {
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Giorno</th>
          <th scope="col" className="number">
            Click
          </th>
        </tr>
      </thead>
      <tbody>
        {rows.toReversed().map((row) => (
          <tr key={row.day}>
            <td>{formatLongDay(row.day)}</td>
            <td className="number">{formatNumber(row.clicks)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Breakdown({ title, rows, total, unnamed }) {
  const max = Math.max(...rows.map((row) => row.clicks));
  return (
    <div className="breakdown">
      <h3>{title}</h3>
      <ul>
        {rows.map((row) => (
          <li key={row.name ?? ""} title={`${Math.round((row.clicks / total) * 100)}% dei click`}>
            <span className="name">{row.name ?? unnamed}</span>
            <span className="number">{formatNumber(row.clicks)}</span>
            <span className="bar" style={{ width: `${(row.clicks / max) * 100}%` }} />
          </li>
        ))}
      </ul>
    </div>
  );
}
