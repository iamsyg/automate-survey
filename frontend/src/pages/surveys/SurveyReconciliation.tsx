import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { reconciliationService } from "../../services/reconciliationService";
import type { ReconciliationResult, ReconciliationStatus } from "../../types/reconciliation";
import ReconciliationCard from "../../components/ReconciliationCard";
import { mockReconciliationFixture } from "../../fixtures/reconciliation";

const USE_MOCK = import.meta.env.DEV && import.meta.env.VITE_USE_MOCK_RESPONSES === "true";

type FilterStatus = "all" | ReconciliationStatus;

const STATUS_OPTIONS: { value: FilterStatus; label: string }[] = [
  { value: "all", label: "All" },
  { value: "needs_clarification", label: "Needs Clarification" },
  { value: "incomplete", label: "Incomplete" },
  { value: "human_review", label: "Human Review" },
  { value: "consistent", label: "Consistent" },
];

export default function SurveyReconciliation() {
  const { id: surveyIdStr } = useParams<{ id: string }>();
  const surveyId = Number(surveyIdStr);

  const [results, setResults] = useState<ReconciliationResult[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filterStatus, setFilterStatus] = useState<FilterStatus>("all");
  const [recalculating, setRecalculating] = useState(false);
  const [recalcMsg, setRecalcMsg] = useState<string | null>(null);

  function load(currentPage = 1) {
    setLoading(true);
    setError(null);

    if (USE_MOCK) {
      const all = mockReconciliationFixture.items.filter((r) =>
        filterStatus === "all" ? true : r.status === filterStatus
      );
      setResults(all);
      setTotal(all.length);
      setPages(1);
      setLoading(false);
      return;
    }

    const params: Record<string, unknown> = { page: currentPage, page_size: 20 };
    if (filterStatus !== "all") params.status = filterStatus;

    reconciliationService
      .listForSurvey(surveyId, params)
      .then((data) => {
        setResults(data.items);
        setTotal(data.total);
        setPages(data.pages);
      })
      .catch(() => setError("Failed to load reconciliation results."))
      .finally(() => setLoading(false));
  }

  useEffect(() => { load(1); setPage(1); }, [surveyId, filterStatus]);

  async function handleRecalculate() {
    if (USE_MOCK) {
      setRecalcMsg("Recalculation is not available in mock mode.");
      return;
    }
    setRecalculating(true);
    setRecalcMsg(null);
    try {
      const result = await reconciliationService.recalculate(surveyId);
      setRecalcMsg(`Recalculated ${result.recalculated} result${result.recalculated !== 1 ? "s" : ""}.`);
      load(page);
    } catch {
      setRecalcMsg("Recalculation failed. Please try again.");
    } finally {
      setRecalculating(false);
    }
  }

  // Summary counts
  const counts = results.reduce<Record<string, number>>((acc, r) => {
    acc[r.status] = (acc[r.status] ?? 0) + 1;
    return acc;
  }, {});

  const unresolvedCount = (counts["needs_clarification"] ?? 0) +
    (counts["incomplete"] ?? 0) +
    (counts["human_review"] ?? 0);

  return (
    <div className="mt-6 space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h3 className="font-semibold text-gray-800">
            Reconciliation
            {total > 0 && <span className="ml-2 text-sm font-normal text-gray-400">({total})</span>}
          </h3>
          {unresolvedCount > 0 && (
            <p className="text-xs text-yellow-700 mt-0.5">
              {unresolvedCount} unresolved {unresolvedCount === 1 ? "issue" : "issues"} requiring attention
            </p>
          )}
        </div>
        <div className="flex items-center gap-3">
          {USE_MOCK && (
            <span className="text-xs bg-yellow-100 text-yellow-700 border border-yellow-200 rounded px-2 py-0.5">
              Using mock data
            </span>
          )}
          {!USE_MOCK && (
            <button
              type="button"
              onClick={() => load(page)}
              disabled={loading || recalculating}
              className="px-3 py-1.5 text-xs border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50"
            >
              Refresh results
            </button>
          )}
          <button
            onClick={handleRecalculate}
            disabled={recalculating}
            className="px-3 py-1.5 text-xs border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50"
          >
            {recalculating ? "Recalculating…" : "↻ Recalculate"}
          </button>
        </div>
      </div>

      {recalcMsg && (
        <p className="text-xs text-gray-600 bg-gray-50 border border-gray-200 rounded px-3 py-2">
          {recalcMsg}
        </p>
      )}

      {/* Summary pills */}
      {results.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {Object.entries(counts).map(([status, count]) => (
            <span key={status} className="text-xs bg-white border border-gray-200 rounded-full px-3 py-1 text-gray-600">
              {count} {status.replace(/_/g, " ")}
            </span>
          ))}
        </div>
      )}

      {/* Filter */}
      <div className="flex flex-wrap gap-1">
        {STATUS_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            onClick={() => setFilterStatus(opt.value)}
            className={`px-3 py-1 text-xs rounded-full border transition-colors ${
              filterStatus === opt.value
                ? "bg-blue-600 text-white border-blue-600"
                : "bg-white text-gray-600 border-gray-300 hover:bg-gray-50"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* Loading */}
      {loading && <p className="text-sm text-gray-400">Loading reconciliation results…</p>}

      {/* Error */}
      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => load(page)} className="text-xs underline ml-3">Retry</button>
        </div>
      )}

      {/* Empty */}
      {!loading && !error && results.length === 0 && (
        <p className="text-sm text-gray-400">
          {filterStatus !== "all"
            ? "No results match the selected filter."
            : "No reconciliation results yet. Complete voice sessions and extract responses to generate results."}
        </p>
      )}

      {/* Results — unresolved first, then consistent */}
      {!loading && !error && results.length > 0 && (
        <div className="space-y-3">
          {/* Unresolved first */}
          {results
            .filter((r) => r.status !== "consistent")
            .map((r) => <ReconciliationCard key={r.id} result={r} />)}
          {/* Consistent collapsed */}
          {results
            .filter((r) => r.status === "consistent")
            .map((r) => <ReconciliationCard key={r.id} result={r} />)}
        </div>
      )}

      {/* Pagination */}
      {!USE_MOCK && pages > 1 && (
        <div className="flex items-center gap-3 text-sm text-gray-500">
          <button
            disabled={page === 1}
            onClick={() => { setPage((p) => p - 1); load(page - 1); }}
            className="px-3 py-1 border rounded disabled:opacity-40 hover:bg-gray-50"
          >
            Previous
          </button>
          <span>Page {page} of {pages}</span>
          <button
            disabled={page === pages}
            onClick={() => { setPage((p) => p + 1); load(page + 1); }}
            className="px-3 py-1 border rounded disabled:opacity-40 hover:bg-gray-50"
          >
            Next
          </button>
        </div>
      )}

      {/* Important note for reviewer */}
      <p className="text-xs text-gray-400 border-t border-gray-100 pt-3">
        A differing answer does not automatically mean a respondent was incorrect. Reconciliation surfaces discrepancies for human review only.
      </p>
    </div>
  );
}
