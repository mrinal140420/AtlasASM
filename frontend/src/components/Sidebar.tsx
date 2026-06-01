import { NavLink } from 'react-router';
import { Menu, LayoutDashboard, Server, Network, Radar } from 'lucide-react';
import { useAppStore } from '../store/appStore';
import { ThemeToggle } from './ThemeToggle';

export function Sidebar() {
  const { sidebarOpen, setSidebarOpen } = useAppStore();

  return (
    <>
      <div 
        className={`fixed inset-y-0 left-0 z-50 flex flex-col bg-surface-1/80 backdrop-blur-xl border-r border-border transition-all duration-300 ${sidebarOpen ? 'w-64' : 'w-[72px] -translate-x-full md:translate-x-0'}`}
      >
        <div className={`flex items-center h-16 border-b border-border ${sidebarOpen ? 'px-4 justify-between' : 'px-0 justify-center'}`}>
          <button 
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2 rounded-md text-text-secondary hover:text-text-primary hover:bg-surface-2 transition-colors flex items-center justify-center w-10 h-10"
            title="Toggle Sidebar"
          >
            <Menu className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {[
            { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
            { to: '/assets', icon: Server, label: 'Assets' },
            { to: '/graph', icon: Network, label: 'Graph' },
            { to: '/scans', icon: Radar, label: 'Scans' }
          ].map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center px-3 py-2 rounded-md transition-colors duration-150 group text-sm ${
                  isActive 
                    ? 'bg-surface-2 text-text-primary font-medium' 
                    : 'text-text-secondary hover:bg-surface-2 hover:text-text-primary'
                }`
              }
            >
              <item.icon className="w-5 h-5 flex-shrink-0" />
              {sidebarOpen && <span className="ml-3 font-medium truncate">{item.label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-border flex items-center justify-between">
          <ThemeToggle />
          {sidebarOpen && <span className="text-xs text-text-muted font-mono">v1.0.0</span>}
        </div>
      </div>

      {sidebarOpen && (
        <div 
          className="fixed inset-0 z-40 bg-black/20 backdrop-blur-sm md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
    </>
  );
}
