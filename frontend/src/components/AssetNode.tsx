import { Handle, Position } from '@xyflow/react';
import { RiskBadge } from './RiskBadge';
import type { GraphNode } from '../types';

export function AssetNode({ data }: { data: Record<string, any> }) {
  const node = data as unknown as GraphNode;
  const statusColor = node.status === 'alive' ? 'bg-status-alive' : node.status === 'dead' ? 'bg-status-dead' : 'bg-status-unknown';
  
  return (
    <div className="!bg-[var(--color-surface-1)] !text-[var(--color-text-primary)] w-[260px] relative p-4 border-l-4 rounded-md shadow-lg border border-y-[var(--color-border)] border-r-[var(--color-border)]" style={{ borderLeftColor: `var(--color-risk-${node.risk_score >= 90 ? 'critical' : node.risk_score >= 70 ? 'high' : node.risk_score >= 50 ? 'medium' : 'low'})` }}>
      <Handle type="target" position={Position.Left} className="!bg-[var(--color-accent-cyan)] !w-3 !h-3 !-left-1.5 !border-none" />
      
      <div className="flex justify-between items-start mb-3">
        <div className="flex items-center gap-2">
           <div className={`w-2.5 h-2.5 rounded-full ${statusColor}`} title={`Status: ${node.status}`} />
           <span className="text-xs font-medium uppercase !text-[var(--color-text-secondary)]">{node.status}</span>
        </div>
        <RiskBadge score={node.risk_score} size="sm" />
      </div>
      
      <div className="font-mono text-sm font-semibold !text-[var(--color-text-primary)] mb-3 break-words">
        {node.label}
      </div>
      
      <div className="space-y-2 mt-3 pt-3 border-t border-border">
         {/* IP Addresses */}
         {node.ip_addresses && node.ip_addresses.length > 0 && (
           <div className="flex items-center gap-2 text-xs !text-[var(--color-text-secondary)]">
             <span className="font-medium min-w-[36px]">IPs:</span>
             <span className="font-mono truncate">{node.ip_addresses.join(', ')}</span>
           </div>
         )}
         
         {/* Open Ports */}
         {node.open_ports && node.open_ports.length > 0 && (
           <div className="flex items-center gap-2 text-xs !text-[var(--color-text-secondary)]">
             <span className="font-medium min-w-[36px]">Ports:</span>
             <span className="font-mono !text-[var(--color-accent-cyan)] truncate">{node.open_ports.join(', ')}</span>
           </div>
         )}
         
         {/* Tech Stack */}
         {node.tech_stack && node.tech_stack.length > 0 && (
          <div className="flex flex-wrap gap-1 mt-2">
            {node.tech_stack.slice(0, 4).map(tech => (
              <span key={tech} className="text-[9px] px-1.5 py-0.5 rounded bg-surface-2 text-text-secondary border border-border/50">
                {tech}
              </span>
            ))}
            {node.tech_stack.length > 4 && (
              <span className="text-[9px] px-1.5 py-0.5 rounded bg-surface-2 text-text-muted border border-border/50">
                +{node.tech_stack.length - 4}
              </span>
            )}
          </div>
         )}
      </div>

      <Handle type="source" position={Position.Right} className="!bg-[var(--color-accent-cyan)] !w-3 !h-3 !-right-1.5 !border-none" />
    </div>
  );
}
