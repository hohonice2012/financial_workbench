import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { ArrowLeft, MessageSquare, X } from 'lucide-react'
import PDFViewer from '@/components/PDFViewer'
import ChatPanel from '@/components/ChatPanel'
import { useReport } from '@/hooks/useReports'
import { useChatSession } from '@/hooks/useChat'

function ReportDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { data: report, isLoading, error } = useReport(id!)
  const [isChatOpen, setIsChatOpen] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const createSession = useChatSession(id!)

  // Create session once when component mounts
  useEffect(() => {
    if (!sessionId) {
      createSession.mutate(undefined, {
        onSuccess: (session) => {
          setSessionId(session.id)
        },
      })
    }
  }, [id]) // Only recreate when report ID changes

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">加载中...</p>
        </div>
      </div>
    )
  }

  if (error || !report) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-600">加载失败</p>
          <Link to="/" className="mt-4 inline-block text-primary-600 hover:text-primary-700">
            返回首页
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-full mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center gap-4">
            <Link
              to="/"
              className="flex items-center gap-2 text-gray-600 hover:text-gray-900 transition-colors"
            >
              <ArrowLeft size={20} />
              <span>返回</span>
            </Link>
            <div className="flex-1">
              <h1 className="text-xl font-bold text-gray-900 truncate">
                {report.title || report.filename}
              </h1>
              <div className="flex gap-4 mt-1 text-sm text-gray-600">
                <span>{report.broker}</span>
                {report.company_name && <span>• {report.company_name}</span>}
                {report.stock_codes && report.stock_codes.length > 0 && (
                  <span>• {report.stock_codes.join(', ')}</span>
                )}
                <span>• {report.report_date ? new Date(report.report_date).toLocaleDateString('zh-CN') : '未标日期'}</span>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="h-[calc(100vh-88px)] flex relative">
        {/* PDF Viewer */}
        <div className="flex-1">
          <PDFViewer reportId={id!} />
        </div>

        {/* AI助手唤起按钮 */}
        {!isChatOpen && (
          <button
            onClick={() => setIsChatOpen(true)}
            className="fixed bottom-8 right-8 w-14 h-14 bg-primary-600 text-white rounded-full shadow-lg hover:bg-primary-700 transition-all flex items-center justify-center group z-10"
            title="打开AI助手"
          >
            <MessageSquare size={24} />
            <span className="absolute right-16 bg-gray-900 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap">
              AI助手
            </span>
          </button>
        )}

        {/* Chat Panel - 可折叠侧边栏 */}
        <div
          className={`fixed top-[88px] right-0 h-[calc(100vh-88px)] w-96 bg-white shadow-xl transform transition-transform duration-300 ease-in-out z-20 ${
            isChatOpen ? 'translate-x-0' : 'translate-x-full'
          }`}
        >
          {/* 关闭按钮 */}
          <button
            onClick={() => setIsChatOpen(false)}
            className="absolute top-4 right-4 p-1 text-gray-400 hover:text-gray-600 transition-colors z-30"
            title="关闭AI助手"
          >
            <X size={20} />
          </button>
          
          <ChatPanel reportId={id!} sessionId={sessionId} />
        </div>

        {/* 遮罩层（可选） */}
        {isChatOpen && (
          <div
            className="fixed inset-0 bg-black bg-opacity-20 z-10"
            onClick={() => setIsChatOpen(false)}
          />
        )}
      </main>
    </div>
  )
}

export default ReportDetailPage
