export function LoadingSkeleton({ variant = 'card', count = 1 }: { variant?: 'card' | 'table-row' | 'text' | 'chart', count?: number }) {
  const elements = Array.from({ length: count });

  if (variant === 'table-row') {
    return (
      <>
        {elements.map((_, i) => (
          <tr key={i} className="border-b border-border">
            <td className="py-3 px-4"><div className="h-4 bg-surface-3 rounded w-32 animate-[shimmer_2s_infinite] bg-[length:400%_100%] bg-gradient-to-r from-surface-3 via-surface-4 to-surface-3" /></td>
            <td className="py-3 px-4"><div className="h-4 bg-surface-3 rounded w-16 animate-[shimmer_2s_infinite] bg-[length:400%_100%] bg-gradient-to-r from-surface-3 via-surface-4 to-surface-3" /></td>
            <td className="py-3 px-4"><div className="h-6 bg-surface-3 rounded-full w-20 animate-[shimmer_2s_infinite] bg-[length:400%_100%] bg-gradient-to-r from-surface-3 via-surface-4 to-surface-3" /></td>
            <td className="py-3 px-4"><div className="h-4 bg-surface-3 rounded w-24 animate-[shimmer_2s_infinite] bg-[length:400%_100%] bg-gradient-to-r from-surface-3 via-surface-4 to-surface-3" /></td>
          </tr>
        ))}
      </>
    );
  }

  return (
    <>
      {elements.map((_, i) => (
        <div key={i} className="glass-card p-6 animate-[shimmer_2s_infinite] bg-[length:400%_100%] bg-gradient-to-r from-surface-1 via-surface-2 to-surface-1 border border-border">
          {variant === 'card' && (
            <div className="space-y-4">
              <div className="h-10 w-10 rounded-full bg-surface-3" />
              <div className="h-4 w-24 bg-surface-3 rounded" />
              <div className="h-8 w-16 bg-surface-3 rounded" />
            </div>
          )}
          {variant === 'text' && (
            <div className="space-y-3">
              <div className="h-4 w-3/4 bg-surface-3 rounded" />
              <div className="h-4 w-1/2 bg-surface-3 rounded" />
            </div>
          )}
          {variant === 'chart' && (
            <div className="h-48 w-full bg-surface-3 rounded" />
          )}
        </div>
      ))}
    </>
  );
}
