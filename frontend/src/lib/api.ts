import type {
  DashboardStats,
  Asset,
  ScanJob,
  GraphData,
  Alert,
  Snapshot,
  PaginatedResponse,
} from '../types';

const API_BASE = import.meta.env.VITE_API_URL || '';
const API_PREFIX = `${API_BASE}/api/v1`;

class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = 'ApiError';
  }
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_PREFIX}${url}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  });

  if (!res.ok) {
    throw new ApiError(res.status, `API Error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

export const api = {
  // Dashboard
  getStats: (target?: string) =>
    request<DashboardStats>(`/dashboard/stats${target ? `?target=${target}` : ''}`),

  // Assets
  getAssets: (params: Record<string, string>) =>
    request<PaginatedResponse<Asset>>(`/assets?${new URLSearchParams(params)}`),

  getAsset: (id: string) => request<Asset>(`/assets/${id}`),

  getAssetHistory: (id: string) => request<Snapshot[]>(`/assets/${id}/history`),

  triageFinding: (
    id: string,
    factor: string,
    status: 'open' | 'accepted_risk' | 'false_positive'
  ) =>
    request<Asset>(`/assets/${id}/findings`, {
      method: 'PATCH',
      body: JSON.stringify({ factor, status }),
    }),

  // Scans
  triggerScan: (target: string, modules: string[]) =>
    request<{ scan_id: string; status: string }>('/scans', {
      method: 'POST',
      body: JSON.stringify({ target, modules }),
    }),

  getScan: (id: string) => request<ScanJob>(`/scans/${id}`),

  getScans: (params?: Record<string, string>) =>
    request<PaginatedResponse<ScanJob>>(
      `/scans${params ? `?${new URLSearchParams(params)}` : ''}`
    ),

  // Graph
  getGraph: (target: string, minRisk?: number) =>
    request<GraphData>(
      `/graph?target=${target}${minRisk !== undefined ? `&min_risk=${minRisk}` : ''}`
    ),

  // Alerts
  getAlerts: (params?: Record<string, string>) =>
    request<PaginatedResponse<Alert>>(
      `/alerts${params ? `?${new URLSearchParams(params)}` : ''}`
    ),

  dismissAlert: (id: string) =>
    request<{ ok: boolean }>(`/alerts/${id}/dismiss`, { method: 'POST' }),
};

export { ApiError };
