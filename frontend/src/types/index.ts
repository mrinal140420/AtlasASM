export interface Asset {
  id: string;
  target: string;
  subdomain: string;
  ip_addresses: string[];
  cname?: string | null;
  cdn_provider?: string | null;
  status: 'alive' | 'dead' | 'unknown';
  http_status_code: number | null;
  title: string | null;
  tech_stack: string[];
  service_stack?: {
    frontend?: string[];
    backend?: string[];
    server?: string[];
    cdn?: string[];
    tools?: string[];
  };
  open_ports: number[];
  services: Record<string, string>;
  tls_info?: {
    tls_valid?: boolean;
    tls_self_signed?: boolean;
    tls_issuer?: string | null;
    tls_expires_at?: string | null;
    tls_expiry_days?: number | null;
    tls_protocol?: string | null;
    tls_error?: string | null;
  } | null;
  tls_expiry_days?: number | null;
  security_headers?: {
    grade: string;
    present: string[];
    missing: string[];
    leaking_headers: string[];
  } | null;
  security_header_grade?: string | null;
  cookie_issues?: Array<{
    cookie: string;
    missing_flags: string[];
  }>;
  exposed_secrets?: Array<{
    type: string;
    redacted_value: string;
    source: string;
  }>;
  exposed_paths?: Array<{
    path: string;
    finding: string;
    status_code: number;
  }>;
  takeover_risk?: {
    provider: string;
    cname: string;
    confidence: string;
    reason: string;
  } | null;
  finding_status?: Record<string, 'open' | 'accepted_risk' | 'false_positive'>;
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
