import type { ReconciliationStatus } from "../types/reconciliation";

const styles: Record<ReconciliationStatus, string> = {
  consistent: "bg-green-50 text-green-700 border border-green-200",
  needs_clarification: "bg-yellow-50 text-yellow-700 border border-yellow-200",
  incomplete: "bg-orange-50 text-orange-700 border border-orange-200",
  human_review: "bg-red-50 text-red-700 border border-red-200",
};

const labels: Record<ReconciliationStatus, string> = {
  consistent: "Consistent",
  needs_clarification: "Needs Clarification",
  incomplete: "Incomplete",
  human_review: "Human Review",
};

export default function ReconciliationStatusBadge({ status }: { status: ReconciliationStatus }) {
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${styles[status]}`}>
      {labels[status]}
    </span>
  );
}
