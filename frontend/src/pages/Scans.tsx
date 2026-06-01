import { Download, Loader2 } from 'lucide-react';
import { useState } from 'react';
import { ScanTrigger } from '../components/ScanTrigger';
import { useScans } from '../hooks/useScanStatus';
import { formatDistanceToNow } from 'date-fns';
import { generatePdfReport } from '../lib/reportGenerator';

import { PageHeader } from '../components/PageHeader';

export function Scans() {
  const { data: scans, refetch } = useScans();
  const [exportingScanId, setExportingScanId] = useState<string | null>(null);

  const handleExport = async (scanId: string, targetDomain: string) => {
    try {
      setExportingScanId(scanId);
      await generatePdfReport(targetDomain);
    } catch (err) {
      alert("Failed to generate scan report. Please try again.");
    } finally {
      setExportingScanId(null);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-8 animate-fade-in">
      <PageHeader 
        title="Scans & Automation"
        description="Launch modular scans to discover, fingerprint, and port-scan your target domains. AtlasASM uses industry-standard tools to map your attack surface."
        info="Scan a website first to generate its respective graph and risk score."
      />

      <div className="max-w-2xl animate-fade-in stagger-1">
        <ScanTrigger onTriggered={() => refetch()} />
      </div>

      <div className="animate-fade-in stagger-2">
        <h2 className="text-lg font-semibold text-text-primary mb-4">Scan History</h2>
        <div className="glass-card overflow-hidden">
          <table className="w-full text-left text-sm whitespace-nowrap">
            <thead className="bg-surface-2/50 text-text-secondary border-b border-border">
              <tr>
                <th className="py-3 px-4 font-medium">Target</th>
                <th className="py-3 px-4 font-medium">Status</th>
                <th className="py-3 px-4 font-medium">Modules</th>
                <th className="py-3 px-4 font-medium">Assets Found</th>
                <th className="py-3 px-4 font-medium">Started</th>
                <th className="py-3 px-4 font-medium text-right">Report</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {scans?.items?.map(scan => (
                <tr key={scan.id} className="hover:bg-surface-2/30">
                  <td className="py-3 px-4 font-mono font-medium text-text-primary">{scan.target}</td>
                  <td className="py-3 px-4">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                      scan.status === 'completed' ? 'bg-status-alive/10 text-status-alive' :
                      scan.status === 'failed' ? 'bg-risk-critical/10 text-risk-critical' :
                      scan.status === 'running' ? 'bg-accent-cyan/10 text-accent-cyan animate-pulse' :
                      'bg-surface-3 text-text-secondary'
                    }`}>
                      {scan.status.toUpperCase()}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    <div className="flex gap-1.5 flex-wrap">
                      {scan.modules.map(m => {
                        return (
                          <span key={m} className="px-2 py-1 bg-surface-3 rounded-md text-[10px] text-text-secondary uppercase flex items-center shadow-sm border border-border">
                            {m === 'discovery' && <svg className="w-3 h-3 mr-1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" x2="16.65" y1="21" y2="16.65"/></svg>}
                            {m === 'fingerprint' && <svg className="w-3 h-3 mr-1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M2 12C2 17.5 6.5 22 12 22C17.5 22 22 17.5 22 12C22 6.5 17.5 2 12 2C6.5 2 2 6.5 2 12Z"/><path d="M9 12h6"/><path d="M12 9v6"/></svg>}
                            {m === 'ports' && <svg className="w-3 h-3 mr-1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M3 9h18"/><path d="M9 21V9"/></svg>}
                            {m}
                          </span>
                        );
                      })}
                    </div>
                  </td>
                  <td className="py-3 px-4 text-text-primary font-mono">{scan.assets_found || '-'}</td>
                  <td className="py-3 px-4 text-text-secondary text-xs">
                    {formatDistanceToNow(new Date(scan.started_at), { addSuffix: true })}
                  </td>
                  <td className="py-3 px-4 text-right">
                    {scan.status === 'completed' && (
                      <button
                        onClick={() => handleExport(scan.id, scan.target)}
                        disabled={exportingScanId === scan.id}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-surface-3 hover:bg-surface-4 text-text-primary rounded-md text-xs font-medium transition-colors border border-border disabled:opacity-50"
                      >
                        {exportingScanId === scan.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                        Export
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {!scans?.items?.length && (
                <tr><td colSpan={6} className="py-8 text-center text-text-muted">No scans found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
