interface RiskBadgeProps {
  score: number;
  size?: 'sm' | 'md' | 'lg';
}

function getRiskLevel(score: number) {
  if (score >= 90) return { label: 'Critical', color: 'risk-critical', glow: true };
  if (score >= 70) return { label: 'High', color: 'risk-high', glow: false };
  if (score >= 50) return { label: 'Medium', color: 'risk-medium', glow: false };
  return { label: 'Low', color: 'risk-low', glow: false };
}

export function RiskBadge({ score, size = 'sm' }: RiskBadgeProps) {
  const { label, color, glow } = getRiskLevel(score);

  const sizeClasses = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-sm',
    lg: 'px-3 py-1.5 text-base font-semibold',
  };

  const colorMap: Record<string, string> = {
    'risk-critical': 'bg-risk-critical/10 text-risk-critical border-risk-critical/20',
    'risk-high': 'bg-risk-high/10 text-risk-high border-risk-high/20',
    'risk-medium': 'bg-risk-medium/10 text-risk-medium border-risk-medium/20',
    'risk-low': 'bg-risk-low/10 text-risk-low border-risk-low/20',
  };

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border font-medium tabular-nums
        ${sizeClasses[size]} ${colorMap[color]}
        ${glow ? 'animate-pulse-glow' : ''}
        transition-all duration-200`}
      title={`Risk Score: ${score} (${label})`}
    >
      <span className="font-mono font-bold">{score}</span>
      {size !== 'sm' && <span className="opacity-75">· {label}</span>}
    </span>
  );
}

export function getRiskColor(score: number): string {
  if (score >= 90) return 'var(--color-risk-critical)';
  if (score >= 70) return 'var(--color-risk-high)';
  if (score >= 50) return 'var(--color-risk-medium)';
  return 'var(--color-risk-low)';
}
