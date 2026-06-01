import { useState } from 'react';
import { Info, X } from 'lucide-react';

export function DemoBanner() {
  const [dismissed, setDismissed] = useState(() => {
    return sessionStorage.getItem('atlasasm-demo-banner-dismissed') === 'true';
  });

  if (dismissed) return null;

  const handleDismiss = () => {
    setDismissed(true);
    sessionStorage.setItem('atlasasm-demo-banner-dismissed', 'true');
  };

  return (
    <div
      id="demo-banner"
      className="animate-slide-down relative overflow-hidden rounded-xl mb-6"
    >
      {/* Gradient border effect */}
      <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-[var(--color-accent-cyan)] via-[var(--color-accent-violet)] to-[var(--color-accent-cyan)] p-[1px]">
        <div className="h-full w-full rounded-xl bg-[var(--color-surface-1)]" />
      </div>

      {/* Content */}
      <div className="relative flex items-center gap-3 px-4 py-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[var(--color-accent-cyan)]/10">
          <Info size={16} className="text-[var(--color-accent-cyan)]" />
        </div>
        <p className="flex-1 text-sm text-[var(--color-text-secondary)]">
          <span className="font-medium text-[var(--color-text-primary)]">Demo Mode</span>
          {' — '}Viewing pre-seeded scan data. Trigger a new scan to see live results from your infrastructure.
        </p>
        <button
          id="demo-banner-dismiss"
          onClick={handleDismiss}
          className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-[var(--color-text-muted)] transition-all duration-200 hover:bg-[var(--color-surface-3)] hover:text-[var(--color-text-primary)] cursor-pointer"
        >
          <X size={14} />
        </button>
      </div>
    </div>
  );
}
