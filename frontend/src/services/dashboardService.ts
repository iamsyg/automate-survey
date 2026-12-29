import api from "./api";

export interface StatusCount { status: string; count: number }
export interface TrendPoint { date: string; sessions: number; completed: number; responses: number }
export interface DashboardMetrics {
  days: number;
  timezone: string;
  generated_at: string;
  summary: {
    surveys: number; active_surveys: number; respondents: number; sessions: number;
    completed_sessions: number; responses: number; documents: number; documents_to_review: number;
  };
  completion_rate: number;
  survey_statuses: StatusCount[];
  session_statuses: StatusCount[];
  trend: TrendPoint[];
  recent_surveys: Array<{
    id: number; name: string; status: string; created_at: string; respondents: number; sessions: number;
  }>;
}

export interface HealthStatus { status: string; database: string }

export const dashboardService = {
  metrics(days: number) {
    return api.get<DashboardMetrics>("/api/dashboard/metrics", { params: { days }, timeout: 15000 })
      .then((response) => response.data);
  },
  health() {
    return api.get<HealthStatus>("/api/health", {
      timeout: 8000, validateStatus: (status) => status === 200 || status === 503,
    }).then((response) => response.data);
  },
};
