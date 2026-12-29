import type { StatusCount, TrendPoint } from "../services/dashboardService";

const series = [
  { key: "sessions" as const, label: "Sessions created", color: "#2563eb" },
  { key: "completed" as const, label: "Sessions completed", color: "#059669" },
  { key: "responses" as const, label: "Responses", color: "#9333ea" },
];
const colors: Record<string, string> = {
  active: "#2563eb", draft: "#94a3b8", paused: "#d97706", completed: "#059669",
  archived: "#64748b", scheduled: "#64748b", available: "#0891b2", accepted: "#2563eb",
  in_progress: "#7c3aed", declined: "#d97706", failed: "#dc2626", cancelled: "#94a3b8", stopped: "#ea580c",
};

export function statusLabel(status: string) {
  return status.replace(/_/g, " ").replace(/^./, (letter) => letter.toUpperCase());
}

function shortDate(date: string) {
  return new Date(`${date}T00:00:00Z`).toLocaleDateString(undefined, { month: "short", day: "numeric", timeZone: "UTC" });
}

export function ActivityChart({ points }: { points: TrendPoint[] }) {
  const width = 760, height = 250, left = 48, right = 18, top = 15, bottom = 36;
  const plotWidth = width - left - right, plotHeight = height - top - bottom;
  const max = Math.max(4, ...points.flatMap((point) => series.map((item) => point[item.key])));
  const ceiling = Math.ceil(max / 4) * 4;
  const x = (index: number) => left + index * plotWidth / Math.max(1, points.length - 1);
  const y = (value: number) => top + plotHeight * (1 - value / ceiling);
  const tickIndices = [...new Set(Array.from({ length: Math.min(6, points.length) },
    (_, index) => Math.round(index * (points.length - 1) / Math.max(1, Math.min(6, points.length) - 1))))];
  return <section className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5">
    <h3 className="font-semibold text-gray-900">Survey activity</h3>
    <p className="mt-1 text-sm text-gray-500">Daily counts in UTC</p>
    <div className="mt-4 flex flex-wrap gap-x-4 gap-y-2 text-xs text-gray-600">
      {series.map((item) => <span key={item.key} className="flex items-center gap-2">
        <span className="h-2.5 w-2.5 rounded-full" style={{ background: item.color }} />{item.label}
      </span>)}
    </div>
    <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Daily sessions created, sessions completed and responses"
      className="mt-3 w-full">
      <title>Daily survey activity</title>
      {Array.from({ length: 5 }, (_, index) => {
        const value = ceiling * index / 4;
        return <g key={value}>
          <line x1={left} x2={width - right} y1={y(value)} y2={y(value)} stroke="#e5e7eb" />
          <text x={left - 8} y={y(value) + 4} textAnchor="end" fontSize="12" fill="#64748b">{value}</text>
        </g>;
      })}
      {tickIndices.map((index) => points[index] && <text key={index} x={x(index)} y={height - 10}
        textAnchor={index === 0 ? "start" : index === points.length - 1 ? "end" : "middle"}
        fontSize="12" fill="#64748b">{shortDate(points[index].date)}</text>)}
      {series.map((item) => <g key={item.key}>
        <polyline points={points.map((point, index) => `${x(index)},${y(point[item.key])}`).join(" ")}
          fill="none" stroke={item.color} strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
        {points.map((point, index) => <circle key={point.date} cx={x(index)} cy={y(point[item.key])} r="3" fill={item.color}>
          <title>{point.date}: {item.label} {point[item.key]}</title>
        </circle>)}
      </g>)}
    </svg>
    <details className="mt-2 text-xs text-gray-600">
      <summary className="cursor-pointer">View daily data</summary>
      <div className="mt-2 max-h-56 overflow-auto"><table className="w-full text-left">
        <thead><tr><th>Date</th><th>Created</th><th>Completed</th><th>Responses</th></tr></thead>
        <tbody>{points.map((point) => <tr key={point.date} className="border-t border-gray-100">
          <td>{point.date}</td><td>{point.sessions}</td><td>{point.completed}</td><td>{point.responses}</td>
        </tr>)}</tbody>
      </table></div>
    </details>
  </section>;
}

export function StatusChart({ title, counts, donut = false }: { title: string; counts: StatusCount[]; donut?: boolean }) {
  const total = counts.reduce((sum, item) => sum + item.count, 0);
  const circumference = 2 * Math.PI * 48;
  let offset = 0;
  return <section className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5">
    <h3 className="font-semibold text-gray-900">{title}</h3>
    {total === 0 ? <p className="mt-4 text-sm text-gray-500">No data yet.</p> : <>
      {donut && <svg viewBox="0 0 130 130" role="img" aria-label={`${title}, total ${total}`} className="mx-auto mt-3 h-36 w-36">
        <circle cx="65" cy="65" r="48" fill="none" stroke="#e5e7eb" strokeWidth="17" />
        {counts.map((item) => {
          const length = item.count / total * circumference;
          const start = offset;
          offset += length;
          return <circle key={item.status} cx="65" cy="65" r="48" fill="none" stroke={colors[item.status] ?? "#64748b"}
            strokeWidth="17" strokeDasharray={`${length} ${circumference - length}`} strokeDashoffset={-start}
            transform="rotate(-90 65 65)"><title>{statusLabel(item.status)}: {item.count}</title></circle>;
        })}
        <text x="65" y="64" textAnchor="middle" fontSize="20" fontWeight="600" fill="#0f172a">{total}</text>
        <text x="65" y="79" textAnchor="middle" fontSize="10" fill="#64748b">Total</text>
      </svg>}
      <div className="mt-4 space-y-3">
        {counts.map((item) => <div key={item.status}>
          <div className="flex items-center justify-between gap-2 text-sm">
            <span className="flex items-center gap-2 text-gray-600">
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: colors[item.status] ?? "#64748b" }} />
              {statusLabel(item.status)}
            </span>
            <span className="font-medium tabular-nums">{item.count.toLocaleString()}</span>
          </div>
          {!donut && <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-gray-100">
            <div className="h-full rounded-full" style={{ width: `${100 * item.count / total}%`, background: colors[item.status] ?? "#64748b" }} />
          </div>}
        </div>)}
      </div>
    </>}
  </section>;
}
