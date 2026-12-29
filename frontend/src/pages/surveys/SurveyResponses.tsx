import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { responseService } from "../../services/responseService";
import type { SurveyResponse, ResponseStatus } from "../../types/response";
import ResponseCard from "../../components/ResponseCard";
import { mockResponsesFixture } from "../../fixtures/responses";

// Set to true to develop against fixtures without a backend
const USE_MOCK = import.meta.env.DEV && import.meta.env.VITE_USE_MOCK_RESPONSES === "true";

type FilterStatus = "all" | ResponseStatus;

export default function SurveyResponses() {
  const { id: surveyIdStr } = useParams<{ id: string }>();
  const surveyId = Number(surveyIdStr);

  const [responses, setResponses] = useState<SurveyResponse[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filterStatus, setFilterStatus] = useState<FilterStatus>("all");
  const [filterRespondentId, setFilterRespondentId] = useState<string>("");

  function load(currentPage = 1) {
    setLoading(true);
    setError(null);

    if (USE_MOCK) {
      const all = mockResponsesFixture.items.filter((r) => {
        if (filterStatus !== "all" && r.status !== filterStatus) return false;
        if (filterRespondentId && r.respondent_id !== Number(filterRespondentId)) return false;
        return true;
      });
      setResponses(all);
      setTotal(all.length);
      setPages(1);
      setLoading(false);
      return;
    }

    const params: Record<string, unknown> = { page: currentPage, page_size: 20 };
    if (filterRespondentId) params.respondent_id = Number(filterRespondentId);

    responseService
      .listForSurvey(surveyId, params)
      .then((data) => {
        const items = filterStatus === "all"
          ? data.items
          : data.items.filter((r) => r.status === filterStatus);
        setResponses(items);
        setTotal(data.total);
        setPages(data.pages);
      })
      .catch(() => setError("Failed to load responses."))
      .finally(() => setLoading(false));
  }

  useEffect(() => { load(1); setPage(1); }, [surveyId, filterStatus, filterRespondentId]);

  function handleUpdated(updated: SurveyResponse) {
    setResponses((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
  }

  // Group by respondent for display
  const grouped = responses.reduce<Record<string, SurveyResponse[]>>((acc, r) => {
    const key = `${r.respondent_id}:${r.respondent_name}`;
    if (!acc[key]) acc[key] = [];
    acc[key].push(r);
    return acc;
  }, {});

  const statusOptions: { value: FilterStatus; label: string }[] = [
    { value: "all", label: "All" },
    { value: "unconfirmed", label: "Unconfirmed" },
    { value: "confirmed", label: "Confirmed" },
    { value: "corrected", label: "Corrected" },
  ];

  return (
    <div className="mt-6 space-y-5">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-gray-800">
          Responses
          {total > 0 && <span className="ml-2 text-sm font-normal text-gray-400">({total})</span>}
        </h3>
        {USE_MOCK && (
          <span className="text-xs bg-yellow-100 text-yellow-700 border border-yellow-200 rounded px-2 py-0.5">
            Using mock data
          </span>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <div className="flex gap-1">
          {statusOptions.map((opt) => (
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
        <input
          type="number"
          value={filterRespondentId}
          onChange={(e) => setFilterRespondentId(e.target.value)}
          placeholder="Filter by respondent ID…"
          className="border border-gray-300 rounded px-3 py-1 text-xs w-48 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        {filterRespondentId && (
          <button
            onClick={() => setFilterRespondentId("")}
            className="text-xs text-gray-500 hover:text-gray-700"
          >
            Clear
          </button>
        )}
      </div>

      {/* Loading */}
      {loading && <p className="text-sm text-gray-400">Loading responses…</p>}

      {/* Error */}
      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => load(page)} className="text-xs underline ml-3">Retry</button>
        </div>
      )}

      {/* Empty */}
      {!loading && !error && responses.length === 0 && (
        <p className="text-sm text-gray-400">
          {filterStatus !== "all" || filterRespondentId
            ? "No responses match the selected filters."
            : "No responses collected yet. Complete a voice session to see responses here."}
        </p>
      )}

      {/* Grouped by respondent */}
      {!loading && !error && Object.entries(grouped).map(([key, items]) => {
        const [, name] = key.split(":");
        return (
          <div key={key}>
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
              {name}
            </p>
            <div className="space-y-2">
              {items.map((r) => (
                <ResponseCard
                  key={r.id}
                  response={r}
                  onUpdated={handleUpdated}
                  useMock={USE_MOCK}
                />
              ))}
            </div>
          </div>
        );
      })}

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
    </div>
  );
}
