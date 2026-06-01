import { Shield } from 'lucide-react';

interface PageHeaderProps {
  title: string;
  description: string;
  info?: string;
}

export function PageHeader({ title, description, info }: PageHeaderProps) {
  return (
    <div className="flex flex-col md:flex-row gap-6 items-start md:items-center bg-surface-1 border border-border rounded-lg p-6 mb-6 shadow-sm">
      <div className="flex-shrink-0">
        <img src="/logo.png" alt="AtlasASM" className="w-12 h-12 object-contain" />
      </div>
      
      <div className="flex-1">
        <div className="flex items-center gap-3 mb-1">
          <h1 className="text-xl font-bold text-text-primary tracking-tight">
            AtlasASM
          </h1>
          <span className="text-text-muted">/</span>
          <span className="text-lg font-medium text-text-secondary">{title}</span>
        </div>
        <p className="text-text-secondary text-sm leading-relaxed max-w-3xl mt-2">
          {description}
        </p>
        
        {info && (
          <div className="mt-3 inline-flex items-center gap-2 px-2.5 py-1 rounded bg-surface-2 border border-border text-xs font-medium text-text-primary">
            <span className="w-1.5 h-1.5 rounded-full bg-accent-cyan animate-pulse"></span>
            {info}
          </div>
        )}
      </div>
    </div>
  );
}
