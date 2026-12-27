import type { ResponseStatus } from "../types/response";

const styles: Record<ResponseStatus, string> = {
  unconfirmed: "bg-yellow-50 text-yellow-700 border border-yellow-200",
  confirmed: "bg-green-50 text-green-700 border border-green-200",
  corrected: "bg-blue-50 text-blue-700 border border-blue-200",
};

const labels: Record<ResponseStatus, string> = {
  unconfirmed: "Unconfirmed",
  confirmed: "Confirmed",
  corrected: "Corrected",
};

export default function ResponseStatusBadge({ status }: { status: ResponseStatus }) {
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${styles[status]}`}>
      {labels[status]}
    </span>
  );
}
