import { useState } from "react";
import type { SurveyResponse } from "../types/response";
import ResponseStatusBadge from "./ResponseStatusBadge";
import { responseService } from "../services/responseService";

interface Props {
  response: SurveyResponse;
  onUpdated: (updated: SurveyResponse) => void;
  useMock?: boolean;
}

function formatValue(value: unknown, type: string): string {
  if (value === null || value === undefined) return "—";
  if (type === "boolean") return value ? "Yes" : "No";
  return String(value);
}

export default function ResponseCard({ response, onUpdated, useMock = false }: Props) {
  const [expanded, setExpanded] = useState(false);
  const [correcting, setCorrecting] = useState(false);
  const [correctedInput, setCorrectedInput] = useState(
    formatValue(response.confirmed_value?.value ?? response.extracted_value?.value, response.response_type)
  );
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const displayValue = response.confirmed_value ?? response.extracted_value;

  async function handleCorrect(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      let parsed: string | number | boolean = correctedInput;
      if (response.response_type === "integer") parsed = parseInt(correctedInput, 10);
      if (response.response_type === "boolean") parsed = correctedInput.toLowerCase() === "true" || correctedInput.toLowerCase() === "yes";

      if (useMock) {
        // Mock update for fixture-based dev
        onUpdated({
          ...response,
          confirmed_value: { value: parsed },
          status: "corrected",
        });
      } else {
        const updated = await responseService.correct(response.id, {
          corrected_value: { value: parsed },
          note: note.trim() || undefined,
        });
        onUpdated(updated);
      }
      setCorrecting(false);
    } catch {
      setError("Failed to save correction.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
      {/* Header row */}
      <div
        className="flex items-start justify-between px-4 py-3 cursor-pointer hover:bg-gray-50"
        onClick={() => setExpanded((v) => !v)}
      >
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-medium text-gray-900 truncate">{response.question_text}</span>
            <ResponseStatusBadge status={response.status} />
            <span className="text-xs text-gray-400 capitalize">{response.response_type}</span>
          </div>
          <div className="mt-1 flex items-center gap-2 flex-wrap text-xs text-gray-500">
            <span>{response.respondent_name}</span>
            <span>·</span>
            <span>Call #{response.call_session_id}</span>
            {response.confidence_score !== null && (
              <>
                <span>·</span>
                <span>{Math.round(response.confidence_score * 100)}% confidence</span>
              </>
            )}
          </div>
        </div>
        <div className="ml-4 shrink-0 text-sm font-semibold text-gray-800">
          {formatValue(displayValue?.value, response.response_type)}
        </div>
      </div>

      {/* Expanded detail */}
      {expanded && (
        <div className="border-t border-gray-100 px-4 py-3 space-y-3">
          {/* Transcript */}
          <div>
            <p className="text-xs font-medium text-gray-500 mb-1">Original transcript</p>
            <p className="text-sm text-gray-700 bg-gray-50 rounded px-3 py-2 italic">
              "{response.raw_transcript}"
            </p>
          </div>

          {/* Values */}
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <p className="text-xs font-medium text-gray-500 mb-1">Extracted value</p>
              <p className="text-gray-800">{formatValue(response.extracted_value?.value, response.response_type)}</p>
            </div>
            {response.confirmed_value !== null && (
              <div>
                <p className="text-xs font-medium text-gray-500 mb-1">
                  {response.status === "corrected" ? "Corrected value" : "Confirmed value"}
                </p>
                <p className="text-gray-800">{formatValue(response.confirmed_value.value, response.response_type)}</p>
              </div>
            )}
          </div>

          {/* Source */}
          <p className="text-xs text-gray-400">
            Source: {response.source} · Key: <code className="bg-gray-100 px-1 rounded">{response.question_key}</code>
          </p>

          {/* Correction form */}
          {!correcting ? (
            <button
              onClick={(e) => { e.stopPropagation(); setCorrecting(true); }}
              className="text-xs text-blue-600 hover:underline"
            >
              Correct this response
            </button>
          ) : (
            <form onSubmit={handleCorrect} className="space-y-3 pt-1" onClick={(e) => e.stopPropagation()}>
              {error && <p className="text-xs text-red-600">{error}</p>}
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Corrected value</label>
                <input
                  type="text"
                  value={correctedInput}
                  onChange={(e) => setCorrectedInput(e.target.value)}
                  className="w-full border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Note (optional)</label>
                <input
                  type="text"
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  placeholder="Reason for correction…"
                  className="w-full border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  disabled={saving}
                  className="px-3 py-1 bg-blue-600 text-white text-xs rounded hover:bg-blue-700 disabled:opacity-50"
                >
                  {saving ? "Saving…" : "Save correction"}
                </button>
                <button
                  type="button"
                  onClick={() => { setCorrecting(false); setError(null); }}
                  className="px-3 py-1 border border-gray-300 text-xs rounded hover:bg-gray-50"
                >
                  Cancel
                </button>
              </div>
            </form>
          )}
        </div>
      )}
    </div>
  );
}
