import { useQuery } from '@tanstack/react-query'
import { searchApi } from '@/services/api'
import type { SearchFilters } from '@/types'

export const useSearch = (filters: SearchFilters & { skip?: number; limit?: number }) => {
  return useQuery({
    queryKey: ['search', filters],
    queryFn: () => searchApi.search(filters),
    enabled: !!(filters.q || filters.stock_code || filters.industry || filters.broker),
  })
}
