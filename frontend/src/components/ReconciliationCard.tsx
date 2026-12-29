import { useState } from "react";
import type { ReconciliationResult, ComparedValue } from "../types/reconciliation";
import ReconciliationStatusBadge from "./ReconciliationStatusBadge";
import ClarificationPanel from "./ClarificationPanel";

interface Props {
  result: ReconciliationResult;
}

function formatValue(value: string | number | boolean | null): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return String(value);
}

function ValueRow({ cv }: { cv: ComparedValue }) {
  const isMissing = cv.value === null;
  return (
    <div className={`flex items-center justify-between py-2 border-b border-gray-100 last:border-0 ${isMissing ? "opacity-60" : ""}`}>
      <div className="flex items-center gap-2">
        <span className="text-sm text-gray-800">{cv.respondent_name}</span>
        {cv.response_id && (
          <span className="text-xs text-gray-400">Response #{cv.response_id}</span>
        )}
      </div>
      <span className={`text-sm font-medium ${isMissing ? "text-gray-400 italic" : "text-gray-900"}`}>
        {isMissing ? "No response" : formatValue(cv.value)}
      </span>
    </div>
  );
}

export default function ReconciliationCard({ result }: Props) {
  const [expanded, setExpanded] = useState(result.status !== "consistent");

  const missingCount = result.compared_values.filter((cv) => cv.value === null).length;
  const conflictingCount = result.compared_values.filter((cv) => cv.value !== null).length;
  const uniqueValues = new Set(
    result.compared_values
      .filter((cv) => cv.value !== null)
      .map((cv) => String(cv.value))
  );
  const hasConflict = uniqueValues.size > 1;

  return (
    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
      {/* Header */}
      <div
        className="flex items-start justify-between px-4 py-3 cursor-pointer hover:bg-gray-50"
        onClick={() => setExpanded((v) => !v)}
      >
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-medium text-gray-900 truncate">{result.question_text}</span>
            <ReconciliationStatusBadge status={result.status} />
          </div>
          <div className="mt-1 flex items-center gap-2 flex-wrap text-xs text-gray-500">
            {result.respondent_group_name && (
              <span>Group: {result.respondent_group_name}</span>
            )}
            <span>·</span>
            <span>{result.compared_values.length} respondent{result.compared_values.length !== 1 ? "s" : ""}</span>
            {missingCount > 0 && (
              <>
                <span>·</span>
                <span className="text-orange-600">{missingCount} missing</span>
              </>
            )}
            {hasConflict && (
              <>
                <span>·</span>
                <span className="text-yellow-700">{uniqueValues.size} different answers</span>
              </>
            )}
          </div>
        </div>
        <span className="ml-3 text-gray-400 text-xs mt-1">{expanded ? "▲" : "▼"}</span>
      </div>

      {/* Expanded detail */}
      {expanded && (
        <div className="border-t border-gray-100 px-4 py-3 space-y-3">
          {/* Explanation */}
          <div className="bg-gray-50 rounded px-3 py-2">
            <p className="text-xs font-medium text-gray-500 mb-1">Analysis</p>
            <p className="text-sm text-gray-700">{result.explanation}</p>
          </div>

          {/* Compared values */}
          <div>
            <p className="text-xs font-medium text-gray-500 mb-2">
              {result.status === "incomplete" ? "Responses (missing shown separately)" : "Compared responses"}
            </p>

            {/* Missing responses first */}
            {missingCount > 0 && (
              <div className="mb-2">
                <p className="text-xs text-orange-600 font-medium mb-1">Missing</p>
                {result.compared_values
                  .filter((cv) => cv.value === null)
                  .map((cv) => <ValueRow key={cv.respondent_id} cv={cv} />)}
              </div>
            )}

            {/* Present responses */}
            {conflictingCount > 0 && (
              <div>
                {missingCount > 0 && (
                  <p className="text-xs text-gray-500 font-medium mb-1">Collected</p>
                )}
                {result.compared_values
                  .filter((cv) => cv.value !== null)
                  .map((cv) => <ValueRow key={cv.respondent_id} cv={cv} />)}
              </div>
            )}
          </div>

          <p className="text-xs text-gray-400">
            Key: <code className="bg-gray-100 px-1 rounded">{result.question_key}</code>
            {" · "}Updated {new Date(result.updated_at).toLocaleString()}
          </p>
          <ClarificationPanel key={`${result.survey_id}:${result.id}`} result={result} />
        </div>
      )}
    </div>
  );
}
