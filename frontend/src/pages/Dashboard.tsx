import { useEffect, useState } from "react";
import api from "../services/api";

export default function Dashboard() {
  const [status, setStatus] = useState<"loading" | "ok" | "error">("loading");

  useEffect(() => {
    api
      .get("/api/health")
      .then(() => setStatus("ok"))
      .catch(() => setStatus("error"));
  }, []);

  return (
    <div>
      <h2 className="text-xl font-semibold mb-4">Dashboard</h2>
      <div className="bg-white rounded-lg border border-gray-200 p-6 max-w-sm">
        <p className="text-sm text-gray-500 mb-2">Backend status</p>
        {status === "loading" && (
          <span className="text-gray-400 text-sm">Checking…</span>
        )}
        {status === "ok" && (
          <span className="text-green-600 font-medium text-sm">Connected</span>
        )}
        {status === "error" && (
          <span className="text-red-500 font-medium text-sm">
            Unreachable — make sure the backend is running
          </span>
        )}
      </div>
    </div>
  );
}
