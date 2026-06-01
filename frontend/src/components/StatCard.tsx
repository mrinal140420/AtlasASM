import type { LucideProps } from 'lucide-react';
import type { ForwardRefExoticComponent, RefAttributes } from 'react';

interface StatCardProps {
  icon: ForwardRefExoticComponent<Omit<LucideProps, "ref"> & RefAttributes<SVGSVGElement>>;
  label: string;
  value: number;
  delta?: string;
  color?: string;
}

export function StatCard({ icon: Icon, label, value, delta, color = 'cyan' }: StatCardProps) {
  const colorMap: Record<string, string> = {
    cyan: 'text-accent-cyan bg-accent-cyan/10',
    green: 'text-status-alive bg-status-alive/10',
    orange: 'text-risk-high bg-risk-high/10',
    red: 'text-risk-critical bg-risk-critical/10'
  };

  return (
    <div className="glass-card p-5 group relative overflow-hidden transition-all duration-300">
      <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
        <Icon className="w-24 h-24" />
      </div>
      
      <div className="flex items-start justify-between relative z-10">
        <div>
          <p className="text-sm font-medium text-text-secondary mb-1">{label}</p>
          <div className="flex items-baseline gap-3">
            <h3 className="text-3xl font-bold text-text-primary tracking-tight animate-[count-up_0.5s_ease-out]">
              {value.toLocaleString()}
            </h3>
            {delta && (
              <span className={`text-sm font-medium ${delta.startsWith('+') ? 'text-status-alive' : 'text-risk-critical'}`}>
                {delta}
              </span>
            )}
          </div>
        </div>
        
        <div className={`p-3 rounded-full ${colorMap[color] || colorMap.cyan}`}>
          <Icon className="w-6 h-6" />
        </div>
      </div>
    </div>
  );
}
