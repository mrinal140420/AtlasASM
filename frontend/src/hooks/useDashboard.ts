import { useQuery } from '@tanstack/react-query';
import { api } from '../lib/api';

export function useDashboard(target?: string) {
  return useQuery({
    queryKey: ['dashboard', target],
    queryFn: () => api.getStats(target),
    refetchInterval: 30000,
  });
}
