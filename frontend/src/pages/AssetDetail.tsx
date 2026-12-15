import { useState } from 'react';
import { useParams, Link } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft, Globe, Lock, ShieldAlert, Activity, Database,
  Clock, AlertTriangle, ShieldCheck, KeyRound, Cookie, Server, CheckCircle2,
} from 'lucide-react';
import { useAsset, useAssetHistory } from '../hooks/useAssets';
import { api } from '../lib/api';
import { RiskBadge } from '../components/RiskBadge';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { XAxis, YAxis, Tooltip, ResponsiveContainer, Area, AreaChart } from 'recharts';
import { format, parseISO } from 'date-fns';
import { PageHeader } from '../components/PageHeader';

export function AssetDetail() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const { data: asset, isLoading } = useAsset(id!);
  const { data: history } = useAssetHistory(id!);
  const [triaging, setTriaging] = useState<string | null>(null);

  if (isLoading) return <div className="p-6 max-w-7xl mx-auto"><LoadingSkeleton variant="card" /></div>;
  if (!asset) return <div className="p-6 text-center text-text-muted">Asset not found</div>;

  const chartData = history ? [...history].reverse().map(h => ({
    date: format(parseISO(h.snapshot_date), 'MMM dd'),
    score: (h.state.risk_score as number) || 0,
  })) : [];

  const handleTriage = async (factor: string, status: 'open' | 'accepted_risk' | 'false_positive') => {
    setTriaging(factor);
    try {
      await api.triageFinding(asset.id, factor, status);
      await queryClient.invalidateQueries({ queryKey: ['asset', id] });
      await queryClient.invalidateQueries({ queryKey: ['assets'] });
    } finally {
      setTriaging(null);
    }
  };

  const stack = asset.service_stack;
  const hasCategorizedStack = stack && Object.values(stack).some(arr => (arr?.length ?? 0) > 0);
  const secrets = asset.exposed_secrets ?? [];
  const cookieIssues = asset.cookie_issues ?? [];
  const exposedPaths = asset.exposed_paths ?? [];
  const findingStatus = asset.finding_status ?? {};

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6 animate-[fade-in_0.3s]">
      <Link to="/assets" className="inline-flex items-center gap-2 text-sm text-text-muted hover:text-text-primary transition-colors">
        <ArrowLeft className="w-4 h-4" /> Back to Assets
      </Link>

      <PageHeader
        title="Asset Intelligence"
        description="Deep security posture: DNS/CDN, TLS certificate, HTTP security headers, cookies, service stack, and exposed secrets."
        info={`Status: ${asset.status.toUpperCase()}`}
      />

      {/* Header Card */}
      <div className="glass-card p-6 md:p-8">
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-6">
          <div>
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
                asset.status === 'alive' ? 'bg-status-alive/10 text-status-alive border-status-alive/20' :
                asset.status === 'dead' ? 'bg-status-dead/10 text-status-dead border-status-dead/20' :
                'bg-status-unknown/10 text-status-unknown border-status-unknown/20'
              }`}>
                <span className={`w-1.5 h-1.5 rounded-full ${asset.status === 'alive' ? 'bg-status-alive animate-pulse' : asset.status === 'dead' ? 'bg-status-dead' : 'bg-status-unknown'}`} />
                {asset.status.toUpperCase()}
              </span>
              {asset.http_status_code && (
                <span className="px-2 py-1 bg-surface-2 rounded text-xs font-mono text-text-secondary border border-border">
                  HTTP {asset.http_status_code}
                </span>
              )}
              {asset.cdn_provider && (
                <span className="px-2 py-1 bg-accent-cyan/10 text-accent-cyan rounded text-xs font-medium border border-accent-cyan/20">
                  CDN: {asset.cdn_provider}
                </span>
              )}
              {asset.security_header_grade && (
                <span className={`px-2 py-1 rounded text-xs font-mono font-semibold border ${
                  ['A', 'B'].includes(asset.security_header_grade)
                    ? 'bg-status-alive/10 text-status-alive border-status-alive/20'
                    : asset.security_header_grade === 'C'
                    ? 'bg-risk-medium/10 text-risk-medium border-risk-medium/20'
                    : 'bg-risk-critical/10 text-risk-critical border-risk-critical/20'
                }`}>
                  Headers: {asset.security_header_grade}
                </span>
              )}
            </div>
            <h1 className="text-3xl md:text-4xl font-bold font-mono text-text-primary break-all">
              {asset.subdomain}
            </h1>
            {asset.cname && (
              <p className="mt-1 text-xs font-mono text-text-muted">CNAME → {asset.cname}</p>
            )}
            {asset.title && (
              <p className="mt-2 text-text-secondary text-lg border-l-2 border-accent-cyan pl-3">{asset.title}</p>
            )}
            <div className="mt-4 flex flex-wrap gap-2">
              {asset.ip_addresses.map(ip => (
                <span key={ip} className="px-2.5 py-1 bg-surface-2 rounded-md text-xs font-mono text-text-secondary border border-border flex items-center gap-1.5">
                  <Globe className="w-3 h-3" /> {ip}
                </span>
              ))}
            </div>
          </div>

          <div className="flex-shrink-0 flex flex-col items-end">
            <RiskBadge score={asset.risk_score} size="lg" />
            <div className="mt-3 flex items-center gap-1.5 text-xs text-text-muted">
              <Clock className="w-3.5 h-3.5" /> First seen: {format(new Date(asset.first_seen), 'MMM dd, yyyy')}
            </div>
          </div>
        </div>
      </div>

      {/* Takeover / Secrets / Exposed Paths Banner */}
      {(asset.takeover_risk || secrets.length > 0 || exposedPaths.length > 0) && (
        <div className="glass-card p-6 border-risk-critical/40 bg-risk-critical/5 space-y-4">
          <h2 className="text-lg font-semibold text-risk-critical flex items-center gap-2">
            <KeyRound className="w-5 h-5" /> Critical Exposures Detected
          </h2>
          {asset.takeover_risk && (
            <div className="p-3 rounded-lg bg-surface-1 border border-risk-critical/30 text-sm">
              <span className="font-semibold text-risk-critical">Subdomain Takeover ({asset.takeover_risk.provider}):</span>{' '}
              <span className="text-text-secondary">{asset.takeover_risk.reason}</span>
            </div>
          )}
          {secrets.length > 0 && (
            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-text-secondary">Exposed API Keys & Secrets (Redacted)</p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {secrets.map((s, idx) => (
                  <div key={idx} className="p-2.5 rounded-lg bg-surface-1 border border-border flex items-center justify-between text-xs font-mono">
                    <span className="text-risk-critical font-semibold">{s.type}</span>
                    <span className="text-text-secondary">{s.redacted_value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
          {exposedPaths.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {exposedPaths.map((p, idx) => (
                <span key={idx} className="px-2.5 py-1 rounded bg-surface-1 border border-risk-critical/30 text-xs font-mono text-risk-critical">
                  {p.path} (HTTP {p.status_code})
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk Factors + Triage */}
        <div className="glass-card p-6 lg:col-span-1">
          <h2 className="text-lg font-semibold text-text-primary flex items-center gap-2 mb-4">
            <ShieldAlert className="w-5 h-5 text-risk-critical" /> Risk Factors & Triage
          </h2>
          {asset.risk_factors.length > 0 ? (
            <ul className="space-y-3">
              {asset.risk_factors.map(factor => {
                const status = findingStatus[factor] || 'open';
                const suppressed = status !== 'open';
                return (
                  <li key={factor} className={`p-3 rounded-lg border ${
                    suppressed ? 'bg-surface-2/50 border-border opacity-70' : 'bg-risk-critical/5 border-risk-critical/20'
                  }`}>
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-start gap-2">
                        {suppressed ? (
                          <CheckCircle2 className="w-4 h-4 text-status-alive flex-shrink-0 mt-0.5" />
                        ) : (
                          <AlertTriangle className="w-4 h-4 text-risk-critical flex-shrink-0 mt-0.5" />
                        )}
                        <span className="text-sm text-text-primary font-medium">
                          {factor.split('_').join(' ').replace(/\b\w/g, l => l.toUpperCase())}
                        </span>
                      </div>
                      {suppressed && (
                        <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-surface-3 text-text-muted">
                          {status.replace('_', ' ')}
                        </span>
                      )}
                    </div>
                    {!factor.startsWith('context_') && (
                      <div className="mt-2 flex gap-2">
                        {status === 'open' ? (
                          <>
                            <button
                              disabled={triaging === factor}
                              onClick={() => handleTriage(factor, 'accepted_risk')}
                              className="text-[11px] px-2 py-0.5 rounded bg-surface-2 hover:bg-surface-3 text-text-secondary border border-border cursor-pointer"
                            >
                              Accept Risk
                            </button>
                            <button
                              disabled={triaging === factor}
                              onClick={() => handleTriage(factor, 'false_positive')}
                              className="text-[11px] px-2 py-0.5 rounded bg-surface-2 hover:bg-surface-3 text-text-secondary border border-border cursor-pointer"
                            >
                              False Positive
                            </button>
                          </>
                        ) : (
                          <button
                            disabled={triaging === factor}
                            onClick={() => handleTriage(factor, 'open')}
                            className="text-[11px] px-2 py-0.5 rounded bg-surface-2 hover:bg-surface-3 text-accent-cyan border border-border cursor-pointer"
                          >
                            Reopen
                          </button>
                        )}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          ) : (
            <div className="flex flex-col items-center justify-center h-32 text-text-muted">
              <ShieldAlert className="w-8 h-8 mb-2 opacity-30 text-status-alive" />
              <p className="text-sm">No risk factors identified</p>
            </div>
          )}
        </div>

        {/* Service Stack & Security Posture */}
        <div className="glass-card p-6 lg:col-span-2 space-y-6">
          <div>
            <h2 className="text-lg font-semibold text-text-primary flex items-center gap-2 mb-4">
              <Database className="w-5 h-5 text-accent-violet" /> Service & Technology Stack
            </h2>
            {hasCategorizedStack ? (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {(['frontend', 'backend', 'server', 'cdn', 'tools'] as const).map(cat => {
                  const items = stack?.[cat] ?? [];
                  if (items.length === 0) return null;
                  return (
                    <div key={cat} className="p-3 rounded-lg bg-surface-2/60 border border-border">
                      <p className="text-xs font-semibold uppercase tracking-wider text-text-muted mb-2">{cat}</p>
                      <div className="flex flex-wrap gap-1.5">
                        {items.map(t => (
                          <span key={t} className="px-2 py-0.5 bg-surface-1 text-text-primary border border-border rounded text-xs font-medium">
                            {t}
                          </span>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="flex flex-wrap gap-2">
                {asset.tech_stack.length > 0 ? asset.tech_stack.map(tech => (
                  <span key={tech} className="px-3 py-1.5 bg-surface-2 text-text-primary border border-border rounded-md text-sm font-medium">
                    {tech}
                  </span>
                )) : <span className="text-text-muted text-sm italic">No technologies detected</span>}
              </div>
            )}
          </div>

          {/* TLS & HTTP Security Headers */}
          <div className="border-t border-border pt-6 grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2 mb-3">
                <Lock className="w-4 h-4 text-accent-cyan" /> TLS Certificate
              </h3>
              {asset.tls_info ? (
                <div className="space-y-1.5 text-xs text-text-secondary bg-surface-2/50 p-3 rounded-lg border border-border">
                  <div>Status: <span className={asset.tls_info.tls_valid ? 'text-status-alive font-semibold' : 'text-risk-critical font-semibold'}>{asset.tls_info.tls_valid ? 'Valid' : 'Invalid / Self-Signed'}</span></div>
                  {asset.tls_info.tls_issuer && <div>Issuer: {asset.tls_info.tls_issuer}</div>}
                  {asset.tls_expiry_days !== null && asset.tls_expiry_days !== undefined && (
                    <div>Expires in: <span className="font-mono font-semibold">{asset.tls_expiry_days} days</span></div>
                  )}
                  {asset.tls_info.tls_protocol && <div>Protocol: <span className="font-mono">{asset.tls_info.tls_protocol}</span></div>}
                </div>
              ) : (
                <p className="text-xs text-text-muted italic">No TLS metadata captured</p>
              )}
            </div>

            <div>
              <h3 className="text-sm font-semibold text-text-primary flex items-center gap-2 mb-3">
                <ShieldCheck className="w-4 h-4 text-accent-violet" /> Security Headers & Cookies
              </h3>
              {asset.security_headers ? (
                <div className="space-y-2 text-xs bg-surface-2/50 p-3 rounded-lg border border-border">
                  <div>Grade: <span className="font-mono font-bold text-text-primary">{asset.security_headers.grade}</span></div>
                  {asset.security_headers.missing.length > 0 && (
                    <div className="text-text-muted">Missing: <span className="font-mono text-text-secondary">{asset.security_headers.missing.join(', ')}</span></div>
                  )}
                  {asset.security_headers.leaking_headers.length > 0 && (
                    <div className="text-risk-medium flex items-start gap-1">
                      <Server className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                      <span className="font-mono">{asset.security_headers.leaking_headers.join(' | ')}</span>
                    </div>
                  )}
                  {cookieIssues.length > 0 && (
                    <div className="text-risk-medium flex items-start gap-1">
                      <Cookie className="w-3.5 h-3.5 mt-0.5 shrink-0" />
                      <span>{cookieIssues.length} cookie(s) missing flags ({cookieIssues.map(c => `${c.cookie}: ${c.missing_flags.join('/')}`).join('; ')})</span>
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-xs text-text-muted italic">No HTTP header analysis captured</p>
              )}
            </div>
          </div>
        </div>

        {/* Score History Chart */}
        <div className="glass-card p-6 lg:col-span-3">
          <h2 className="text-lg font-semibold text-text-primary flex items-center gap-2 mb-6">
            <Activity className="w-5 h-5 text-accent-blue" /> Risk Score Trend
          </h2>
          <div className="h-[250px] w-full">
            {chartData.length > 1 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 5, right: 0, left: -20, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorScore" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="var(--color-risk-critical)" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="var(--color-risk-critical)" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="date" stroke="var(--color-text-muted)" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke="var(--color-text-muted)" fontSize={12} tickLine={false} axisLine={false} domain={[0, 100]} />
                  <Tooltip
                    contentStyle={{ backgroundColor: 'var(--color-surface-2)', borderColor: 'var(--color-border)', borderRadius: '8px' }}
                    itemStyle={{ color: 'var(--color-text-primary)' }}
                  />
                  <Area type="monotone" dataKey="score" stroke="var(--color-risk-critical)" strokeWidth={2} fillOpacity={1} fill="url(#colorScore)" />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="w-full h-full flex items-center justify-center text-text-muted text-sm border border-dashed border-border rounded-lg">
                Not enough historical data to show trend.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
