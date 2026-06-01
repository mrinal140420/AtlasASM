import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../lib/api';

export function useAlerts(params?: Record<string, string>) {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ['alerts', params],
    queryFn: () => api.getAlerts(params),
    refetchInterval: 10000,
  });

  const dismissAlert = useMutation({
    mutationFn: (id: string) => api.dismissAlert(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
  });

  return { ...query, dismissAlert };
}
