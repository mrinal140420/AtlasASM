import { useState, useEffect } from 'react';
import { Search, Filter, ArrowUpDown } from 'lucide-react';
import { useAssets } from '../hooks/useAssets';
import { RiskBadge } from '../components/RiskBadge';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { Link, useNavigate, useLocation } from 'react-router';
import { formatDistanceToNow } from 'date-fns';
import { PageHeader } from '../components/PageHeader';

export function Assets() {
  const navigate = useNavigate();
  const location = useLocation();
  const queryParams = new URLSearchParams(location.search);
  
  const [params, setParams] = useState<Record<string, string>>({
    page: queryParams.get('page') || '1',
    limit: queryParams.get('limit') || '20',
    sort_by: queryParams.get('sort_by') || 'last_seen',
    order: queryParams.get('order') || 'desc',
    status: queryParams.get('status') || '',
    search: queryParams.get('search') || '',
  });

  const { data, isLoading } = useAssets(params);

  useEffect(() => {
    const newParams = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) newParams.set(k, v);
    });
    navigate({ search: newParams.toString() }, { replace: true });
  }, [params, navigate]);

  const updateParam = (key: string, value: string) => {
    setParams(prev => ({ ...prev, [key]: value, page: '1' }));
  };

  const handleSort = (field: string) => {
    setParams(prev => ({
      ...prev,
      sort_by: field,
      order: prev.sort_by === field && prev.order === 'desc' ? 'asc' : 'desc',
      page: '1'
    }));
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <PageHeader 
        title="Asset Inventory"
        description="Comprehensive list of all discovered subdomains, IP addresses, and alive hosts mapped to your target domains."
        info={`Total assets discovered: ${data?.total || '...'}`}
      />

      {/* Filters */}
      <div className="glass-card p-4 flex flex-wrap gap-4 items-center animate-fade-in stagger-1">
        <div className="relative flex-1 min-w-[250px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted" />
          <input
            type="text"
            placeholder="Search subdomains..."
            value={params.search || ''}
            onChange={e => updateParam('search', e.target.value)}
            className="w-full bg-surface-2 border border-border rounded-md py-1.5 pl-9 pr-3 text-sm text-text-primary focus:border-accent-cyan focus:outline-none"
          />
        </div>
        
        <div className="flex items-center gap-2 text-sm">
          <Filter className="w-4 h-4 text-text-muted" />
          <select 
            value={params.status || ''} 
            onChange={e => updateParam('status', e.target.value)}
            className="bg-surface-2 border border-border rounded-md py-1.5 pl-2 pr-6 text-text-primary focus:border-accent-cyan focus:outline-none appearance-none"
          >
            <option value="">All Status</option>
            <option value="alive">Alive</option>
            <option value="dead">Dead</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="glass-card overflow-hidden animate-fade-in stagger-2">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm whitespace-nowrap">
            <thead className="bg-surface-2/50 text-text-secondary border-b border-border">
              <tr>
                <th className="py-3 pl-6 pr-3 font-medium cursor-pointer hover:text-text-primary" onClick={() => handleSort('subdomain')}>
                  <div className="flex items-center gap-1">Subdomain <ArrowUpDown className="w-3 h-3" /></div>
                </th>
                <th className="py-3 px-3 font-medium cursor-pointer hover:text-text-primary" onClick={() => handleSort('risk_score')}>
                  <div className="flex items-center gap-1">Risk Score <ArrowUpDown className="w-3 h-3" /></div>
                </th>
                <th className="py-3 px-3 font-medium">Status</th>
                <th className="py-3 px-3 font-medium">Tech Stack</th>
                <th className="py-3 px-3 font-medium">Open Ports</th>
                <th className="py-3 pr-6 pl-3 font-medium cursor-pointer hover:text-text-primary" onClick={() => handleSort('last_seen')}>
                  <div className="flex items-center gap-1">Last Seen <ArrowUpDown className="w-3 h-3" /></div>
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {isLoading ? (
                <LoadingSkeleton variant="table-row" count={10} />
              ) : data?.items.length === 0 ? (
                <tr><td colSpan={6} className="py-12 text-center text-text-muted">No assets found matching your criteria.</td></tr>
              ) : (
                data?.items.map(asset => (
                  <tr key={asset.id} className="hover:bg-surface-2/30 transition-colors group">
                    <td className="py-3 pl-6 pr-3">
                      <Link to={`/assets/${asset.id}`} className="font-mono text-text-primary group-hover:text-accent-cyan transition-colors">
                        {asset.subdomain}
                      </Link>
                    </td>
                    <td className="py-3 px-3">
                      <RiskBadge score={asset.risk_score} size="sm" />
                    </td>
                    <td className="py-3 px-3">
                      <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-medium border ${
                        asset.status === 'alive' ? 'bg-status-alive/10 text-status-alive border-status-alive/20' :
                        asset.status === 'dead' ? 'bg-status-dead/10 text-status-dead border-status-dead/20' :
                        'bg-status-unknown/10 text-status-unknown border-status-unknown/20'
                      }`}>
                        <span className={`w-1 h-1 rounded-full ${asset.status === 'alive' ? 'bg-status-alive animate-pulse' : asset.status === 'dead' ? 'bg-status-dead' : 'bg-status-unknown'}`} />
                        {asset.status.toUpperCase()}
                      </span>
                    </td>
                    <td className="py-3 px-3">
                      <div className="flex flex-wrap gap-1 max-w-[200px]">
                        {asset.tech_stack.slice(0, 2).map(tech => (
                          <span key={tech} className="px-1.5 py-0.5 text-[11px] bg-surface-3 text-text-secondary rounded border border-border">{tech}</span>
                        ))}
                        {asset.tech_stack.length > 2 && (
                          <span className="px-1.5 py-0.5 text-[11px] bg-surface-3 text-text-muted rounded border border-border">+{asset.tech_stack.length - 2}</span>
                        )}
                      </div>
                    </td>
                    <td className="py-3 px-3 font-mono text-xs text-text-secondary">
                      {asset.open_ports.slice(0,3).join(', ')}{asset.open_ports.length > 3 ? '...' : ''}
                    </td>
                    <td className="py-3 pr-6 pl-3 text-text-secondary text-xs">
                      {formatDistanceToNow(new Date(asset.last_seen), { addSuffix: true })}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        
        {/* Pagination */}
        {data && data.total > data.limit && (
          <div className="px-6 py-4 border-t border-border flex items-center justify-between text-sm">
            <span className="text-text-muted">
              Showing {(data.page - 1) * data.limit + 1} to {Math.min(data.page * data.limit, data.total)} of {data.total}
            </span>
            <div className="flex gap-2">
              <button 
                disabled={data.page === 1}
                onClick={() => updateParam('page', String(data.page - 1))}
                className="px-3 py-1 rounded bg-surface-2 border border-border text-text-secondary disabled:opacity-50 hover:bg-surface-3 transition-colors"
              >
                Previous
              </button>
              <button 
                disabled={data.page * data.limit >= data.total}
                onClick={() => updateParam('page', String(data.page + 1))}
                className="px-3 py-1 rounded bg-surface-2 border border-border text-text-secondary disabled:opacity-50 hover:bg-surface-3 transition-colors"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
