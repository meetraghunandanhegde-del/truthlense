import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../lib/api';

export function useHistory() {
  const queryClient = useQueryClient();

  const historyQuery = useQuery({
    queryKey: ['history'],
    queryFn: () => api.getHistory(),
    retry: 1,
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number | string) => api.deleteAnalysis(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['history'] });
    },
  });

  return {
    ...historyQuery,
    deleteAnalysis: deleteMutation.mutateAsync,
    isDeleting: deleteMutation.isPending,
  };
}
