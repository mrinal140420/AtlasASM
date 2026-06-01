import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../lib/api';

export function useScans(params?: Record<string, string>) {
  return useQuery({
    queryKey: ['scans', params],
    queryFn: () => api.getScans(params),
    refetchInterval: 10000,
  });
}

export function useScanStatus(scanId: string | null) {
  return useQuery({
    queryKey: ['scan', scanId],
    queryFn: () => api.getScan(scanId!),
    enabled: !!scanId,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data && (data.status === 'completed' || data.status === 'failed')) {
        return false;
      }
      return 3000;
    },
  });
}

export function useTriggerScan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ target, modules }: { target: string; modules: string[] }) =>
      api.triggerScan(target, modules),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scans'] });
    },
  });
}
