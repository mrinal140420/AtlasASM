import { useParams, Link } from 'react-router';
import { ArrowLeft, Globe, Lock, ShieldAlert, Activity, Database, Clock, AlertTriangle } from 'lucide-react';
import { useAsset, useAssetHistory } from '../hooks/useAssets';
import { RiskBadge } from '../components/RiskBadge';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { XAxis, YAxis, Tooltip, ResponsiveContainer, Area, AreaChart } from 'recharts';
import { format, parseISO } from 'date-fns';

import { PageHeader } from '../components/PageHeader';

export function AssetDetail() {
  const { id } = useParams<{ id: string }>();
  const { data: asset, isLoading } = useAsset(id!);
  const { data: history } = useAssetHistory(id!);

  if (isLoading) return <div className="p-6 max-w-7xl mx-auto"><LoadingSkeleton variant="card" /></div>;
  if (!asset) return <div className="p-6 text-center text-text-muted">Asset not found</div>;

  const chartData = history ? [...history].reverse().map(h => ({
    date: format(parseISO(h.snapshot_date), 'MMM dd'),
    score: (h.state.risk_score as number) || 0
  })) : [];

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6 animate-[fade-in_0.3s]">
      <Link to="/assets" className="inline-flex items-center gap-2 text-sm text-text-muted hover:text-text-primary transition-colors">
        <ArrowLeft className="w-4 h-4" /> Back to Assets
      </Link>

      <PageHeader 
        title="Asset Intelligence"
        description="Detailed security profile of the selected asset including open ports, detected technologies, and historical risk scoring."
        info={`Status: ${asset.status.toUpperCase()}`}
      />

      {/* Header Card */}
      <div className="glass-card p-6 md:p-8">
        <div className="flex flex-col md:flex-row md:items-start justify-between gap-6">
          <div>
            <div className="flex items-center gap-3 mb-2">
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
            </div>
            <h1 className="text-3xl md:text-4xl font-bold font-mono text-text-primary break-all">
              {asset.subdomain}
            </h1>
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

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk Factors */}
        <div className="glass-card p-6 lg:col-span-1">
          <h2 className="text-lg font-semibold text-text-primary flex items-center gap-2 mb-4">
            <ShieldAlert className="w-5 h-5 text-risk-critical" /> Risk Factors
          </h2>
          {asset.risk_factors.length > 0 ? (
            <ul className="space-y-3">
              {asset.risk_factors.map(factor => (
                <li key={factor} className="flex items-start gap-2 p-3 rounded-lg bg-risk-critical/5 border border-risk-critical/20">
                  <AlertTriangle className="w-4 h-4 text-risk-critical flex-shrink-0 mt-0.5" />
                  <span className="text-sm text-text-primary font-medium">{factor.split('_').join(' ').replace(/\b\w/g, l => l.toUpperCase())}</span>
                </li>
              ))}
            </ul>
          ) : (
            <div className="flex flex-col items-center justify-center h-32 text-text-muted">
              <ShieldAlert className="w-8 h-8 mb-2 opacity-30 text-status-alive" />
              <p className="text-sm">No risk factors identified</p>
            </div>
          )}
        </div>

        {/* Tech & Ports */}
        <div className="glass-card p-6 lg:col-span-2 space-y-6">
          <div>
            <h2 className="text-lg font-semibold text-text-primary flex items-center gap-2 mb-4">
              <Database className="w-5 h-5 text-accent-violet" /> Technology Stack
            </h2>
            <div className="flex flex-wrap gap-2">
              {asset.tech_stack.length > 0 ? asset.tech_stack.map(tech => (
                <span key={tech} className="px-3 py-1.5 bg-surface-2 text-text-primary border border-border hover:border-accent-violet hover:bg-accent-violet/5 transition-colors rounded-md text-sm font-medium flex items-center shadow-sm">
                  <svg className="w-4 h-4 mr-1.5 text-accent-violet" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
                  {tech}
                </span>
              )) : <span className="text-text-muted text-sm italic">No technologies detected</span>}
            </div>
          </div>

          <div className="border-t border-border pt-6">
            <h2 className="text-lg font-semibold text-text-primary flex items-center gap-2 mb-4">
              <Lock className="w-5 h-5 text-accent-cyan" /> Open Ports
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-text-secondary border-b border-border">
                  <tr>
                    <th className="pb-2 font-medium">Port</th>
                    <th className="pb-2 font-medium">Service</th>
                    <th className="pb-2 font-medium">Version/Banner</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/50">
                  {asset.open_ports.length > 0 ? asset.open_ports.map(port => (
                    <tr key={port}>
                      <td className="py-2 font-mono text-accent-cyan">{port}</td>
                      <td className="py-2 text-text-primary">{asset.services[port.toString()]?.split(' ')[0] || 'unknown'}</td>
                      <td className="py-2 text-text-secondary font-mono text-xs">{asset.services[port.toString()] || '-'}</td>
                    </tr>
                  )) : (
                    <tr><td colSpan={3} className="py-4 text-center text-text-muted italic">No open ports detected</td></tr>
                  )}
                </tbody>
              </table>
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
