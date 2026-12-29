import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ActivityChart, StatusChart, statusLabel } from "../components/DashboardCharts";
import { dashboardService, type DashboardMetrics, type HealthStatus } from "../services/dashboardService";

type Connection = "checking" | "connected" | "degraded" | "unreachable";

function MetricCard({ label, value, detail, to }: { label: string; value: string; detail: string; to?: string }) {
  const content = <>
    <p className="text-sm font-medium text-gray-600">{label}</p>
    <p className="mt-2 text-3xl font-semibold tracking-tight text-gray-900 tabular-nums">{value}</p>
    <p className="mt-1 text-xs text-gray-500">{detail}</p>
  </>;
  const style = "rounded-xl border border-gray-200 bg-white p-4 sm:p-5";
  return to ? <Link to={to} className={`${style} block hover:border-blue-300`}>{content}</Link>
    : <div className={style}>{content}</div>;
}

export default function Dashboard() {
  const [days, setDays] = useState(30);
  const [refresh, setRefresh] = useState(0);
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [connection, setConnection] = useState<Connection>("checking");
  const [metricsError, setMetricsError] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let current = true;
    let inFlight = false;
    async function load() {
      if (inFlight) return;
      inFlight = true;
      setLoading(true);
      await Promise.all([
        dashboardService.health().then((result) => {
          if (!current) return;
          setHealth(result);
          setConnection(result.status === "ok" && result.database === "connected" ? "connected" : "degraded");
        }).catch(() => {
          if (current) { setHealth(null); setConnection("unreachable"); }
        }),
        dashboardService.metrics(days).then((result) => {
          if (current) { setMetrics(result); setMetricsError(false); }
        }).catch(() => {
          if (current) setMetricsError(true);
        }),
      ]);
      inFlight = false;
      if (current) setLoading(false);
    }
    void load();
    const timer = window.setInterval(() => void load(), 30000);
    return () => { current = false; window.clearInterval(timer); };
  }, [days, refresh]);

  const connectionText: Record<Connection, string> = {
    checking: "Checking", connected: "Connected", degraded: "Database unavailable", unreachable: "Unreachable",
  };
  const dot: Record<Connection, string> = {
    checking: "bg-gray-400", connected: "bg-green-500", degraded: "bg-amber-500", unreachable: "bg-red-500",
  };
  const summary = metrics?.summary;
  const number = (value: number) => value.toLocaleString();

  return <div className="mx-auto max-w-7xl space-y-5">
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 className="text-2xl font-semibold tracking-tight text-gray-900">Dashboard</h2>
        <p className="mt-1 text-sm text-gray-500">Survey activity and project overview</p>
      </div>
      <div className="flex items-center gap-2">
        <label className="sr-only" htmlFor="dashboard-period">Activity period</label>
        <select id="dashboard-period" value={days} onChange={(event) => setDays(Number(event.target.value))}
          className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm">
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
          <option value={90}>Last 90 days</option>
        </select>
        <button type="button" onClick={() => setRefresh((value) => value + 1)} disabled={loading}
          className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm font-medium disabled:opacity-50">Refresh</button>
      </div>
    </div>

    <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white px-4 py-3">
      <div className="flex items-center gap-2 text-sm" role="status">
        <span className={`h-2.5 w-2.5 rounded-full ${dot[connection]}`} />
        <span className="font-medium text-gray-700">Backend status</span>
        <span className="text-gray-600">{connectionText[connection]}</span>
        {health?.database === "connected" && <span className="text-xs text-gray-500">· Database connected</span>}
      </div>
      <p className="text-xs text-gray-500">
        {metrics ? `Updated ${new Date(metrics.generated_at).toLocaleString()}` : "Metrics awaiting connection"} · Auto-refresh 30s
      </p>
    </section>

    {metricsError && <p role="alert" className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
      {metrics ? "Metrics could not be refreshed. Showing the last available data." : "Metrics are unavailable. Check the backend and database connection."}
    </p>}
    {!metrics && loading && <p className="text-sm text-gray-500">Loading dashboard metrics…</p>}

    {metrics && summary && <>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <MetricCard label="Surveys" value={number(summary.surveys)} detail={`${number(summary.active_surveys)} active`} to="/surveys" />
        <MetricCard label="Respondents" value={number(summary.respondents)} detail="Across all surveys" to="/respondents" />
        <MetricCard label="Sessions" value={number(summary.sessions)} detail={`${number(summary.completed_sessions)} completed`} to="/calls" />
        <MetricCard label="Responses" value={number(summary.responses)} detail="Structured answers" to="/review" />
        <MetricCard label="Completion rate" value={`${metrics.completion_rate}%`} detail="Completed / all sessions" />
        <MetricCard label="Paper documents" value={number(summary.documents)}
          detail={`${number(summary.documents_to_review)} awaiting review`} to="/surveys" />
      </div>
      <ActivityChart points={metrics.trend} />
      <div className="grid gap-4 md:grid-cols-2">
        <StatusChart title="Survey status" counts={metrics.survey_statuses} donut />
        <StatusChart title="Session status" counts={metrics.session_statuses} />
      </div>
      <section className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5">
        <div className="flex items-center justify-between gap-2">
          <h3 className="font-semibold text-gray-900">Recent surveys</h3>
          <Link to="/surveys" className="text-sm text-blue-700 hover:underline">View all</Link>
        </div>
        {metrics.recent_surveys.length === 0 ? <p className="mt-3 text-sm text-gray-500">No surveys yet.</p> :
          <div className="mt-3 overflow-x-auto"><table className="w-full text-left text-sm">
            <thead className="text-xs text-gray-500"><tr>
              <th className="py-2 pr-3">Survey</th><th className="px-3">Status</th>
              <th className="px-3">Respondents</th><th className="px-3">Sessions</th>
            </tr></thead>
            <tbody>{metrics.recent_surveys.map((survey) => <tr key={survey.id} className="border-t border-gray-100">
              <td className="py-3 pr-3"><Link to={`/surveys/${survey.id}`} className="font-medium text-blue-700 hover:underline">{survey.name}</Link></td>
              <td className="px-3 text-gray-600">{statusLabel(survey.status)}</td>
              <td className="px-3 tabular-nums">{number(survey.respondents)}</td>
              <td className="px-3 tabular-nums">{number(survey.sessions)}</td>
            </tr>)}</tbody>
          </table></div>}
      </section>
      <p className="text-xs text-gray-500">Summary cards and status charts cover all time. Activity uses the selected period in UTC.</p>
    </>}
  </div>;
}
