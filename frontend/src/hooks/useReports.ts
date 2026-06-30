import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { reportApi } from '@/services/api'

export const useReports = (params?: {
  skip?: number
  limit?: number
  stock_code?: string
  broker?: string
}) => {
  return useQuery({
    queryKey: ['reports', params],
    queryFn: () => reportApi.list(params || {}),
  })
}

export const useReport = (id: string) => {
  return useQuery({
    queryKey: ['report', id],
    queryFn: () => reportApi.get(id),
    enabled: !!id,
  })
}

export const useReportContent = (id: string) => {
  return useQuery({
    queryKey: ['report-content', id],
    queryFn: () => reportApi.getContent(id),
    enabled: !!id,
  })
}

export const useTranslateReport = () => {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (id: string) => reportApi.translate(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: ['report-content', id] })
    },
  })
}
