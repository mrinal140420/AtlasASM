import { create } from 'zustand';

interface AppState {
  selectedTarget: string | null;
  sidebarOpen: boolean;
  alertsUnread: number;
  setSelectedTarget: (target: string | null) => void;
  setSidebarOpen: (open: boolean) => void;
  toggleSidebar: () => void;
  setAlertsUnread: (count: number) => void;
}

export const useAppStore = create<AppState>((set) => ({
  selectedTarget: null,
  sidebarOpen: true,
  alertsUnread: 0,
  setSelectedTarget: (target) => set({ selectedTarget: target }),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  setAlertsUnread: (count) => set({ alertsUnread: count }),
}));
