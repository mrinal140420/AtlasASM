import { useQuery } from '@tanstack/react-query';
import { api } from '../lib/api';

export function useGraph(target: string, minRisk?: number) {
  return useQuery({
    queryKey: ['graph', target, minRisk],
    queryFn: () => api.getGraph(target, minRisk),
    enabled: !!target,
    refetchInterval: 60000,
  });
}
