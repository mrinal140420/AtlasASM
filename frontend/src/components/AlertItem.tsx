import { ShieldAlert, AlertTriangle, Info, X } from 'lucide-react';
import type { Alert } from '../types';
import { formatDistanceToNow } from 'date-fns';
import { Link } from 'react-router';

export function AlertItem({ alert, onDismiss }: { alert: Alert, onDismiss?: (id: string) => void }) {
  const Icon = alert.severity === 'critical' ? ShieldAlert : alert.severity === 'high' ? AlertTriangle : Info;
  
  const colors = {
    critical: 'border-risk-critical text-risk-critical',
    high: 'border-risk-high text-risk-high',
    medium: 'border-risk-medium text-risk-medium',
    low: 'border-risk-low text-risk-low',
    info: 'border-risk-info text-risk-info',
  };

  return (
    <div className={`flex items-start gap-3 p-3 rounded-lg bg-surface-1/50 border border-border border-l-[3px] ${colors[alert.severity].split(' ')[0]} animate-[fade-in_0.3s_ease-out]`}>
      <Icon className={`w-5 h-5 flex-shrink-0 mt-0.5 ${colors[alert.severity].split(' ')[1]}`} />
      
      <div className="flex-1 min-w-0">
        <div className="text-sm text-text-primary mb-1">{alert.message}</div>
        <div className="flex items-center gap-2 text-xs text-text-muted">
          <Link to={`/assets/${alert.asset_id}`} className="font-mono hover:text-accent-cyan transition-colors truncate max-w-[200px]">
            {alert.target}
          </Link>
          <span>•</span>
          <span>{formatDistanceToNow(new Date(alert.created_at), { addSuffix: true })}</span>
        </div>
      </div>

      {onDismiss && (
        <button 
          onClick={() => onDismiss(alert.id)}
          className="p-1.5 rounded-md text-text-muted hover:text-text-primary hover:bg-surface-2 transition-colors flex-shrink-0"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  );
}
