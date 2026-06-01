import { useQuery } from '@tanstack/react-query';
import { api } from '../lib/api';

export function useAssets(params: Record<string, string>) {
  return useQuery({
    queryKey: ['assets', params],
    queryFn: () => api.getAssets(params),
    refetchInterval: 30000,
  });
}

export function useAsset(id: string) {
  return useQuery({
    queryKey: ['asset', id],
    queryFn: () => api.getAsset(id),
    enabled: !!id,
  });
}

export function useAssetHistory(id: string) {
  return useQuery({
    queryKey: ['asset-history', id],
    queryFn: () => api.getAssetHistory(id),
    enabled: !!id,
  });
}
