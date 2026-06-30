import { Link } from 'react-router-dom'
import { FileText, Calendar, Building2 } from 'lucide-react'
import { Report } from '@/types'
import { format } from 'date-fns'
import { zhCN } from 'date-fns/locale'

interface ReportCardProps {
  report: Report
}

function ReportCard({ report }: ReportCardProps) {
  return (
    <Link
      to={`/report/${report.id}`}
      className="card group cursor-pointer overflow-hidden"
    >
      <div className="flex items-start gap-4">
        <div className="flex-shrink-0">
          <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center group-hover:bg-primary-200 transition-colors">
            <FileText className="w-6 h-6 text-primary-600" />
          </div>
        </div>

        <div className="flex-1 min-w-0">
          <h3 className="text-lg font-semibold text-gray-900 group-hover:text-primary-600 transition-colors line-clamp-2 break-all">
            {report.title || report.filename}
          </h3>

          {report.company_name && (
            <p className="mt-1 text-sm text-gray-600 truncate break-all">
              {report.company_name}
            </p>
          )}

          {/* 显示研报摘要 */}
          {report.summary && (
            <p className="mt-2 text-sm text-gray-500 line-clamp-2 break-words">
              {report.summary}
            </p>
          )}

          <div className="mt-3 flex flex-wrap gap-3 text-sm text-gray-500">
            <div className="flex items-center gap-1">
              <Building2 className="w-4 h-4" />
              <span>{report.broker}</span>
            </div>

            <div className="flex items-center gap-1">
              <Calendar className="w-4 h-4" />
              <span>
                {report.report_date ? format(new Date(report.report_date), 'yyyy-MM-dd') : '未标日期'}
              </span>
            </div>

            {report.page_count && (
              <span>{report.page_count} 页</span>
            )}
          </div>

          {report.stock_codes && report.stock_codes.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {report.stock_codes.slice(0, 3).map((code) => (
                <span
                  key={code}
                  className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-primary-100 text-primary-800"
                >
                  {code}
                </span>
              ))}
              {report.stock_codes.length > 3 && (
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                  +{report.stock_codes.length - 3}
                </span>
              )}
            </div>
          )}
        </div>
      </div>
    </Link>
  )
}

export default ReportCard
