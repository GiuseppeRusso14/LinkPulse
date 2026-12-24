import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { formatClicks, formatLongDay, formatNumber, formatShortDay } from "../format.js";

const BLUE = "#3b4fd8";
const GRID = "#e2e8f0";
const TICK = { fill: "#64748b", fontSize: 12 };

function DayTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const { day, clicks } = payload[0].payload;
  return (
    <div className="tooltip">
      <strong>{formatClicks(clicks)}</strong>
      <span>{formatLongDay(day)}</span>
    </div>
  );
}

/** Click per giorno: una colonna per ogni giorno del periodo, anche quelli a zero. */
export function DayChart({ rows }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height={240}>
        <BarChart data={rows} margin={{ top: 8, right: 0, bottom: 0, left: 0 }} title="Click per giorno">
          <CartesianGrid vertical={false} stroke={GRID} />
          <XAxis
            dataKey="day"
            tickFormatter={formatShortDay}
            tick={TICK}
            tickLine={false}
            axisLine={{ stroke: GRID }}
            minTickGap={24}
          />
          <YAxis
            allowDecimals={false}
            tickFormatter={formatNumber}
            tick={TICK}
            tickLine={false}
            axisLine={false}
            width="auto"
          />
          <Tooltip content={<DayTooltip />} cursor={{ fill: "#f1f5f9", stroke: "none" }} isAnimationActive={false} />
          <Bar
            dataKey="clicks"
            fill={BLUE}
            activeBar={{ fill: "#6373e3" }}
            maxBarSize={24}
            radius={[4, 4, 0, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
