export function Footer() {
  return (
    <footer className="mt-auto py-6 px-4 md:px-8 border-t border-border bg-surface-1/50 backdrop-blur-sm text-center">
      <p className="text-sm font-medium text-text-secondary">
        &copy; {new Date().getFullYear()} Mrinal Sahoo. All rights reserved.
      </p>
      <p className="text-xs text-text-muted mt-1 font-mono">
        Built for Advanced Attack Surface Management.
      </p>
    </footer>
  );
}
