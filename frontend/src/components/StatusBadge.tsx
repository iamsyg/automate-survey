import type { SurveyStatus } from "../types/survey";

const colours: Record<SurveyStatus, string> = {
  draft: "bg-gray-100 text-gray-600",
  active: "bg-green-100 text-green-700",
  paused: "bg-yellow-100 text-yellow-700",
  completed: "bg-blue-100 text-blue-700",
  archived: "bg-red-100 text-red-600",
};

export default function StatusBadge({ status }: { status: SurveyStatus }) {
  return (
    <span
      className={`inline-block px-2 py-0.5 rounded text-xs font-medium capitalize ${colours[status]}`}
    >
      {status}
    </span>
  );
}
