import { useQuery } from '@tanstack/react-query';
import { api } from '../lib/api';

export function useAnalysis(id: string | number | undefined) {
  return useQuery({
    queryKey: ['analysis', id],
    queryFn: () => (id ? api.getAnalysis(id) : null),
    enabled: !!id,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return 1500;
      if (data.status === 'completed' || data.status === 'failed') {
        return false;
      }
      return 1500; // poll every 1.5s while active
    },
  });
}
