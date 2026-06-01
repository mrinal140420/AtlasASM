import { Routes, Route } from 'react-router';
import { Sidebar } from './components/Sidebar';
import { Dashboard } from './pages/Dashboard';
import { Assets } from './pages/Assets';
import { AssetDetail } from './pages/AssetDetail';
import { Graph } from './pages/Graph';
import { Scans } from './pages/Scans';
import { useTheme } from './hooks/useTheme';
import { useAppStore } from './store/appStore';
import { Menu } from 'lucide-react';

import { Footer } from './components/Footer';

function App() {
  useTheme(); // Initialize theme
  const { sidebarOpen, setSidebarOpen } = useAppStore();

  return (
    <div className="min-h-screen bg-surface-0 flex">
      <Sidebar />
      
      <div className={`flex-1 flex flex-col transition-all duration-300 ${sidebarOpen ? 'md:ml-64' : 'md:ml-[72px]'}`}>
        <header className="h-16 border-b border-border bg-surface-1/50 backdrop-blur-md sticky top-0 z-30 flex items-center px-4 md:hidden">
          <button 
            onClick={() => setSidebarOpen(true)}
            className="p-2 -ml-2 rounded-md text-text-secondary hover:text-text-primary hover:bg-surface-2 transition-colors"
          >
            <Menu className="w-6 h-6" />
          </button>
          <span className="ml-2 font-bold bg-gradient-to-r from-accent-cyan to-accent-violet bg-clip-text text-transparent">
            AtlasASM
          </span>
        </header>

        <main className="flex-1 overflow-x-hidden flex flex-col min-h-[calc(100vh-4rem)]">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/assets" element={<Assets />} />
            <Route path="/assets/:id" element={<AssetDetail />} />
            <Route path="/graph" element={<Graph />} />
            <Route path="/scans" element={<Scans />} />
          </Routes>
          <Footer />
        </main>
      </div>
    </div>
  );
}

export default App;
