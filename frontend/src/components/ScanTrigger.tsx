import { useState } from 'react';
import { Globe, Loader2, Radar } from 'lucide-react';
import { api } from '../lib/api';

export function ScanTrigger({ onTriggered }: { onTriggered?: () => void }) {
  const [target, setTarget] = useState('');
  const [modules, setModules] = useState<string[]>(['discovery', 'fingerprint', 'security']);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const toggleModule = (mod: string) => {
    setModules(prev => prev.includes(mod) ? prev.filter(m => m !== mod) : [...prev, mod]);
  };

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    
    // Basic domain validation
    if (!/^[a-zA-Z0-9][a-zA-Z0-9-]{1,61}[a-zA-Z0-9]\.[a-zA-Z]{2,}$/.test(target)) {
      setError('Please enter a valid domain name (e.g. example.com)');
      return;
    }
    if (modules.length === 0) {
      setError('Please select at least one module');
      return;
    }

    setLoading(true);
    try {
      await api.triggerScan(target, modules);
      setTarget('');
      if (onTriggered) onTriggered();
    } catch (err: any) {
      setError(err.message || 'Failed to trigger scan');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleScan} className="glass-card p-6">
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2.5 rounded-full bg-accent-violet/10 text-accent-violet">
          <Radar className="w-6 h-6" />
        </div>
        <div>
          <h2 className="text-lg font-semibold text-text-primary">Launch Scan</h2>
          <p className="text-sm text-text-muted">Discover assets and vulnerabilities</p>
        </div>
      </div>

      <div className="space-y-5">
        <div>
          <label className="block text-sm font-medium text-text-secondary mb-1.5">Target Domain</label>
          <div className="relative">
            <Globe className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-text-muted" />
            <input
              type="text"
              value={target}
              onChange={e => setTarget(e.target.value)}
              placeholder="example.com"
              className="w-full bg-surface-2 border border-border rounded-lg py-2.5 pl-10 pr-4 text-text-primary focus:outline-none focus:border-accent-cyan focus:ring-1 focus:ring-accent-cyan transition-colors placeholder:text-text-muted"
            />
          </div>
          {error && <p className="mt-1.5 text-sm text-risk-critical animate-[fade-in_0.2s]">{error}</p>}
        </div>

        <div>
          <label className="block text-sm font-medium text-text-secondary mb-2">Modules</label>
          <div className="flex flex-wrap gap-2">
            {['discovery', 'fingerprint', 'security'].map(mod => (
              <button
                key={mod}
                type="button"
                onClick={() => toggleModule(mod)}
                className={`px-3 py-1.5 rounded-full text-sm font-medium transition-all duration-200 border ${
                  modules.includes(mod)
                    ? 'bg-accent-cyan/10 border-accent-cyan/30 text-accent-cyan'
                    : 'bg-surface-2 border-border text-text-muted hover:border-text-muted hover:text-text-secondary'
                }`}
              >
                {mod.charAt(0).toUpperCase() + mod.slice(1)}
              </button>
            ))}
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="btn-primary w-full py-2.5 flex items-center justify-center gap-2 shadow-lg disabled:opacity-70 disabled:cursor-not-allowed"
        >
          {loading ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" />
              <span>Initializing...</span>
            </>
          ) : (
            <>
              <Radar className="w-5 h-5" />
              <span className="font-medium tracking-wide">Launch Scan</span>
            </>
          )}
        </button>
      </div>
    </form>
  );
}
