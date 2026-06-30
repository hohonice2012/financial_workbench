import { useReports } from '@/hooks/useReports'
import ReportCard from './ReportCard'
import { Loader2 } from 'lucide-react'

interface ReportGridProps {
  searchQuery: string
  filters: {
    stock_code: string
    industry: string
    broker: string
    date_from: string
    date_to: string
  }
}

function ReportGrid({ searchQuery, filters }: ReportGridProps) {
  const { data, isLoading, error } = useReports({
    stock_code: filters.stock_code || undefined,
    broker: filters.broker || undefined,
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <Loader2 className="w-8 h-8 animate-spin text-primary-600 mx-auto" />
          <p className="mt-4 text-gray-600">加载研报中...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <p className="text-red-600">加载失败</p>
          <p className="mt-2 text-sm text-gray-600">请检查网络连接或稍后重试</p>
        </div>
      </div>
    )
  }

  if (!data || data.reports.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <p className="text-gray-600">暂无研报</p>
          <p className="mt-2 text-sm text-gray-500">
            请尝试调整筛选条件或导入新的研报
          </p>
        </div>
      </div>
    )
  }

  return (
    <div>
      <div className="mb-4 text-sm text-gray-600">
        共找到 {data.total} 篇研报
      </div>

      <div className="grid gap-6">
        {data.reports.map((report) => (
          <ReportCard key={report.id} report={report} />
        ))}
      </div>
    </div>
  )
}

export default ReportGrid
