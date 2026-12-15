export const API_BASE = "/api/proxy";

export interface TickerItem {
  id: number;
  symbol: string;
  name: string;
  exchange: string;
  yf_symbol: string;
  yf_fallbacks: string;
  market: string;
  currency: string;
  sector: string;
  active: boolean;
  created_at: string;
}

export interface MetricRow {
  ticker_id: number;
  symbol: string;
  name: string;
  exchange: string;
  yf_symbol: string;
  market: string;
  currency: string;
  sector: string;
  last_close_date: string | null;
  last_close_price: number | null;
  n_obs_annual: number;
  n_obs_monthly: number;
  annual_return: number | null;
  monthly_return: number | null;
  annual_volatility: number | null;
  monthly_volatility: number | null;
  annual_ratio: number | null;
  monthly_ratio: number | null;
  min_price_252: number | null;
  min_date_252: string | null;
  max_price_252: number | null;
  max_date_252: string | null;
  pct_from_max: number | null;
  pct_from_min: number | null;
  kurtosis: number | null;
  skewness: number | null;
  signal: "COMPRA" | "MANTENER" | "VENTA" | "INVESTIGAR_OTRA" | string;
  score: number;
  analyst_comment: string | null;
}

export interface SnapshotSummary {
  id: number;
  label: string;
  as_of_date: string;
  start_date: string;
  annual_rf: number;
  monthly_rf: number;
  trigger_type: string;
  ai_provider: string;
  created_at: string;
  ticker_count: number;
}

export interface SnapshotDetail extends SnapshotSummary {
  portfolio_summary_ai: string | null;
  metrics: MetricRow[];
}

export interface EvolutionDeltaRow {
  symbol: string;
  name: string;
  currency: string;
  prev_close: number | null;
  curr_close: number | null;
  price_change_pct: number | null;
  prev_annual_return: number | null;
  curr_annual_return: number | null;
  delta_annual_return: number | null;
  prev_monthly_return: number | null;
  curr_monthly_return: number | null;
  delta_monthly_return: number | null;
  prev_annual_volatility: number | null;
  curr_annual_volatility: number | null;
  delta_annual_volatility: number | null;
  prev_annual_ratio: number | null;
  curr_annual_ratio: number | null;
  delta_annual_ratio: number | null;
  prev_monthly_ratio: number | null;
  curr_monthly_ratio: number | null;
  delta_monthly_ratio: number | null;
  prev_signal: string | null;
  curr_signal: string;
  trend: "MEJORA" | "ESTABLE" | "DETERIORO" | "NUEVO" | string;
}

export interface EvolutionCompare {
  current_snapshot: SnapshotSummary;
  previous_snapshot: SnapshotSummary | null;
  rows: EvolutionDeltaRow[];
}

export interface MatrixTable {
  kind: "prices" | "log_returns";
  start_date: string | null;
  end_date: string | null;
  total_rows: number;
  tickers: { symbol: string; name: string; currency: string; market: string }[];
  rows: Record<string, number | string | null>[];
}

export interface AgentLog {
  id: number;
  run_id: string;
  agent_name: string;
  status: string;
  message: string;
  details_json: string | null;
  created_at: string;
}

export interface SystemStatus {
  active_tickers: number;
  snapshots_count: number;
  latest_as_of_date: string | null;
  default_start_date: string;
  default_end_date: string;
  annual_rf: number;
  monthly_rf: number;
  biweekly_interval_days: number;
  scheduler_enabled: boolean;
  next_scheduled_run: string | null;
  ai_mode: string;
  agents: { name: string; role: string }[];
}

export interface TickerHistoryResponse {
  symbol: string;
  name: string;
  currency: string;
  points: {
    snapshot_id: number;
    label: string;
    as_of_date: string;
    close_price: number | null;
    annual_return: number | null;
    monthly_return: number | null;
    annual_volatility: number | null;
    monthly_volatility: number | null;
    annual_ratio: number | null;
    monthly_ratio: number | null;
    kurtosis: number | null;
    skewness: number | null;
    signal: string;
    score: number;
  }[];
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Error HTTP ${res.status}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  getStatus: () => apiFetch<SystemStatus>("/api/agents/status"),
  getLogs: (limit = 50) => apiFetch<AgentLog[]>(`/api/agents/logs?limit=${limit}`),
  getTickers: () => apiFetch<TickerItem[]>("/api/portfolio/tickers"),
  addTicker: (payload: Omit<TickerItem, "id" | "created_at" | "active">) =>
    apiFetch<TickerItem>("/api/portfolio/tickers", {
      method: "POST",
      body: JSON.stringify({ ...payload, active: true }),
    }),
  deleteTicker: (id: number) =>
    apiFetch<void>(`/api/portfolio/tickers/${id}`, { method: "DELETE" }),

  getLatestSnapshot: () => apiFetch<SnapshotDetail | null>("/api/metrics/latest"),
  getSnapshots: () => apiFetch<SnapshotSummary[]>("/api/metrics/snapshots"),
  getSnapshotById: (id: number) =>
    apiFetch<SnapshotDetail>(`/api/metrics/snapshots/${id}`),
  compareSnapshots: (currentId?: number, previousId?: number) => {
    const params = new URLSearchParams();
    if (currentId) params.set("current_id", String(currentId));
    if (previousId) params.set("previous_id", String(previousId));
    const qs = params.toString();
    return apiFetch<EvolutionCompare | null>(
      `/api/metrics/compare${qs ? `?${qs}` : ""}`
    );
  },
  getTickerHistory: (symbol: string) =>
    apiFetch<TickerHistoryResponse>(`/api/metrics/history/${encodeURIComponent(symbol)}`),

  getMatrix: (
    kind: "prices" | "log_returns",
    startDate?: string,
    endDate?: string,
    descending = true
  ) => {
    const params = new URLSearchParams({
      kind,
      descending: String(descending),
      limit: "600",
    });
    if (startDate) params.set("start_date", startDate);
    if (endDate) params.set("end_date", endDate);
    return apiFetch<MatrixTable>(`/api/prices/matrix?${params.toString()}`);
  },

  runPipeline: (payload: {
    start_date?: string;
    end_date?: string;
    annual_rf?: number;
    monthly_rf?: number;
    label?: string;
    refresh_prices?: boolean;
  }) =>
    apiFetch<{ run_id: string; snapshot: SnapshotDetail }>("/api/agents/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  backfillBiweekly: (steps = 3, endDate?: string, annualRf = 0.15, monthlyRf = 0.02) => {
    const params = new URLSearchParams({
      steps: String(steps),
      annual_rf: String(annualRf),
      monthly_rf: String(monthlyRf),
    });
    if (endDate) params.set("end_date", endDate);
    return apiFetch<{ created_snapshot_ids: number[]; cut_dates: string[] }>(
      `/api/agents/backfill-biweekly?${params.toString()}`,
      { method: "POST" }
    );
  },

  csvDownloadUrl: (kind: "prices" | "log_returns", startDate?: string, endDate?: string) => {
    const params = new URLSearchParams({ kind });
    if (startDate) params.set("start_date", startDate);
    if (endDate) params.set("end_date", endDate);
    return `${API_BASE}/api/prices/export/csv?${params.toString()}`;
  },

  excelDownloadUrl: (snapshotId?: number) => {
    const qs = snapshotId ? `?snapshot_id=${snapshotId}` : "";
    return `${API_BASE}/api/prices/export/excel${qs}`;
  },
};
