import { Server, Wifi, Lock, ShieldAlert, Download, Loader2 } from 'lucide-react';
import { useState } from 'react';
import { generatePdfReport } from '../lib/reportGenerator';
import { useDashboard } from '../hooks/useDashboard';
import { useAlerts } from '../hooks/useAlerts';
import { useAssets } from '../hooks/useAssets';
import { StatCard } from '../components/StatCard';
import { AlertItem } from '../components/AlertItem';
import { RiskBadge } from '../components/RiskBadge';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { Link } from 'react-router';
import { PageHeader } from '../components/PageHeader';

export function Dashboard() {
  const { data: stats, isLoading: statsLoading } = useDashboard();
  const { data: alerts, dismissAlert, isLoading: alertsLoading } = useAlerts({ limit: '10', dismissed: 'false' });
  const { data: topAssets, isLoading: assetsLoading } = useAssets({ sort_by: 'risk_score', order: 'desc', limit: '5' });
  const [isExporting, setIsExporting] = useState(false);

  const generateReport = async () => {
    if (!stats) return;
    try {
      setIsExporting(true);
      await generatePdfReport();
    } catch (err) {
      console.error("Failed to generate report", err);
      alert("Failed to export report. Please try again.");
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6 animate-fade-in">
      <PageHeader 
        title="Overview"
        description="A high-level view of your attack surface. AtlasASM automatically discovers assets, fingerprints technologies, and scores risks across your digital footprint."
        info="Review your active alerts below to prioritize remediation."
      />
      <div className="flex items-center justify-end mb-2">
        <button 
          onClick={generateReport}
          disabled={statsLoading || assetsLoading || isExporting}
          className="btn-primary flex items-center gap-2 px-4 py-2 text-sm disabled:opacity-50 min-w-[150px] justify-center"
        >
          {isExporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />} 
          {isExporting ? 'Generating...' : 'Export Report'}
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statsLoading ? (
          <>
            <div className="stagger-1"><LoadingSkeleton variant="card" /></div>
            <div className="stagger-2"><LoadingSkeleton variant="card" /></div>
            <div className="stagger-3"><LoadingSkeleton variant="card" /></div>
            <div className="stagger-4"><LoadingSkeleton variant="card" /></div>
          </>
        ) : stats ? (
          <>
            <div className="animate-fade-in stagger-1"><StatCard icon={Server} label="Total Assets" value={stats.total_assets} delta={`+${stats.new_assets_24h} (24h)`} color="cyan" /></div>
            <div className="animate-fade-in stagger-2"><StatCard icon={Wifi} label="Alive Hosts" value={stats.alive_hosts} color="green" /></div>
            <div className="animate-fade-in stagger-3"><StatCard icon={Lock} label="Open Ports" value={stats.total_open_ports} color="orange" /></div>
            <div className="animate-fade-in stagger-4"><StatCard icon={ShieldAlert} label="Critical Risk" value={stats.critical_assets} color="red" /></div>
          </>
        ) : null}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 pt-2">
        {/* Top Risky Assets */}
        <div className="lg:col-span-2 glass-card p-5 flex flex-col h-full animate-fade-in stagger-3">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-text-primary">Top Risky Assets</h2>
            <Link to="/assets?sort_by=risk_score&order=desc" className="text-sm text-accent-cyan hover:underline">View all</Link>
          </div>
          
          <div className="flex-1 overflow-x-auto">
            <table className="w-full text-left text-sm whitespace-nowrap">
              <thead>
                <tr className="text-text-secondary border-b border-border">
                  <th className="pb-3 font-medium">Subdomain</th>
                  <th className="pb-3 font-medium">Risk Score</th>
                  <th className="pb-3 font-medium">Status</th>
                  <th className="pb-3 font-medium">Tech Stack</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {assetsLoading ? (
                  <LoadingSkeleton variant="table-row" count={5} />
                ) : topAssets?.items && topAssets.items.length > 0 ? (
                  topAssets.items.map(asset => (
                    <tr key={asset.id} className="hover:bg-surface-2/30 transition-colors group">
                      <td className="py-3 pr-4">
                        <Link to={`/assets/${asset.id}`} className="font-mono text-text-primary group-hover:text-accent-cyan transition-colors">
                          {asset.subdomain}
                        </Link>
                      </td>
                      <td className="py-3 pr-4"><RiskBadge score={asset.risk_score} size="sm" /></td>
                      <td className="py-3 pr-4">
                        <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-medium border ${
                          asset.status === 'alive' ? 'bg-status-alive/10 text-status-alive border-status-alive/20' :
                          asset.status === 'dead' ? 'bg-status-dead/10 text-status-dead border-status-dead/20' :
                          'bg-status-unknown/10 text-status-unknown border-status-unknown/20'
                        }`}>
                          <span className={`w-1.5 h-1.5 rounded-full ${asset.status === 'alive' ? 'bg-status-alive animate-pulse' : asset.status === 'dead' ? 'bg-status-dead' : 'bg-status-unknown'}`} />
                          {asset.status.charAt(0).toUpperCase() + asset.status.slice(1)}
                        </span>
                      </td>
                      <td className="py-3">
                        <div className="flex flex-wrap gap-1">
                          {asset.tech_stack.slice(0, 2).map(tech => (
                            <span key={tech} className="px-1.5 py-0.5 text-[11px] bg-surface-3 text-text-secondary rounded border border-border">{tech}</span>
                          ))}
                          {asset.tech_stack.length > 2 && (
                            <span className="px-1.5 py-0.5 text-[11px] bg-surface-3 text-text-muted rounded border border-border">+{asset.tech_stack.length - 2}</span>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={4}>
                      <div className="flex flex-col items-center justify-center h-48 text-text-muted">
                        <Server className="w-10 h-10 mb-2 opacity-50" />
                        <p>No assets found</p>
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Recent Alerts */}
        <div className="glass-card p-5 flex flex-col h-[400px] animate-fade-in stagger-4">
          <div className="flex items-center justify-between mb-4 flex-shrink-0">
            <h2 className="text-lg font-semibold text-text-primary">Recent Alerts</h2>
            {stats?.active_alerts ? (
              <span className="px-2 py-0.5 rounded border border-risk-critical/30 bg-risk-critical/10 text-risk-critical text-xs font-medium">
                {stats.active_alerts} Active
              </span>
            ) : null}
          </div>
          
          <div className="flex-1 overflow-y-auto pr-2 space-y-3">
            {alertsLoading ? (
              <div className="space-y-3"><LoadingSkeleton variant="card" count={4} /></div>
            ) : alerts?.items && alerts.items.length > 0 ? (
              alerts.items.map(alert => (
                <AlertItem key={alert.id} alert={alert} onDismiss={id => dismissAlert.mutate(id)} />
              ))
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-text-muted">
                <ShieldAlert className="w-10 h-10 mb-2 opacity-30 text-status-alive" />
                <p>No active alerts</p>
                <p className="text-xs mt-1">Your attack surface is quiet.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
