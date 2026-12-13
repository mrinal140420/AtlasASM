export interface Asset {
  id: string;
  target: string;
  subdomain: string;
  ip_addresses: string[];
  status: 'alive' | 'dead' | 'unknown';
  http_status_code: number | null;
  title: string | null;
  tech_stack: string[];
  open_ports: number[];
  services: Record<string, string>;
  risk_score: number;
  risk_factors: string[];
  first_seen: string;
  last_seen: string;
  tags: string[];
}

export interface ScanJob {
  id: string;
  target: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  modules: string[];
  assets_found: number;
  started_at: string;
  completed_at: string | null;
  error: string | null;
}

export interface Alert {
  id: string;
  asset_id: string;
  target: string;
  type: 'new_asset' | 'new_port' | 'risk_increase' | 'asset_gone';
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info';
  message: string;
  dismissed: boolean;
  created_at: string;
}

export interface DashboardStats {
  total_assets: number;
  alive_hosts: number;
  dead_hosts: number;
  total_open_ports: number;
  critical_assets: number;
  high_assets: number;
  medium_assets: number;
  new_assets_24h: number;
  active_alerts: number;
  dismissed_alerts: number;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface GraphNode {
  id: string;
  label: string;
  risk_score: number;
  status: 'alive' | 'dead' | 'unknown';
  tech_stack: string[];
  open_ports: number[];
  ip_addresses?: string[];
  data?: {
    subdomain?: string;
  };
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type: 'same_ip' | 'same_cert' | 'cname_chain' | 'parent_domain';
}

export interface Snapshot {
  id: string;
  asset_id: string;
  snapshot_date: string;
  state: Record<string, unknown>;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
}
