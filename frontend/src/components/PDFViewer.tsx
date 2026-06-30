import { useState, useEffect, useRef } from 'react'
import { Download, Languages, Loader2 } from 'lucide-react'
import { useReportContent } from '@/hooks/useReports'
import { reportApi } from '@/services/api'

interface PDFViewerProps {
  reportId: string
}

function PDFViewer({ reportId }: PDFViewerProps) {
  const [showTranslation, setShowTranslation] = useState(false)
  const [isTranslating, setIsTranslating] = useState(false)
  const [streamedTranslation, setStreamedTranslation] = useState('')
  const eventSourceRef = useRef<EventSource | null>(null)
  const { data: content, isLoading, refetch } = useReportContent(reportId)

  // Cleanup EventSource on unmount
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close()
        eventSourceRef.current = null
      }
    }
  }, [])

  const handleTranslate = () => {
    // If already have cached translation, just toggle view
    if (content?.translated_text && !content.translated_text.includes('[翻译进度:')) {
      setShowTranslation(!showTranslation)
      return
    }

    // If switching to translation view, start streaming
    if (!showTranslation) {
      setShowTranslation(true)
      startStreamingTranslation()
    } else {
      // Switching back to PDF view
      setShowTranslation(false)
      // Stop any ongoing translation
      if (eventSourceRef.current) {
        eventSourceRef.current.close()
        eventSourceRef.current = null
        setIsTranslating(false)
      }
    }
  }

  const startStreamingTranslation = () => {
    setIsTranslating(true)
    setStreamedTranslation('')

    // Close any existing connection
    if (eventSourceRef.current) {
      eventSourceRef.current.close()
    }

    // Create new EventSource for streaming
    const eventSource = new EventSource(
      `${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/reports/${reportId}/translate-stream`
    )

    eventSourceRef.current = eventSource

    eventSource.onmessage = (event) => {
      const chunk = event.data

      if (chunk === '[DONE]') {
        // Translation complete
        console.log('[Translation] Stream completed')
        setIsTranslating(false)
        eventSource.close()
        eventSourceRef.current = null
        // Refresh to get the clean saved version
        refetch()
      } else if (chunk.startsWith('[ERROR:')) {
        // Translation error
        console.error('[Translation] Error:', chunk)
        setStreamedTranslation((prev) => prev + `\n\n${chunk}`)
        setIsTranslating(false)
        eventSource.close()
        eventSourceRef.current = null
      } else {
        // Regular translation chunk
        setStreamedTranslation((prev) => prev + chunk)
      }
    }

    eventSource.onerror = (error) => {
      console.error('[Translation] EventSource error:', error)
      setIsTranslating(false)
      eventSource.close()
      eventSourceRef.current = null
      setStreamedTranslation((prev) => prev + '\n\n[连接错误，请重试]')
    }
  }

  const handleDownload = () => {
    window.open(reportApi.getPDF(reportId), '_blank')
  }

  if (isLoading) {
    return (
      <div className="h-full flex items-center justify-center bg-gray-100">
        <div className="text-center">
          <Loader2 className="w-8 h-8 animate-spin text-primary-600 mx-auto" />
          <p className="mt-4 text-gray-600">加载中...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col bg-gray-100">
      {/* Toolbar */}
      <div className="bg-white border-b border-gray-200 px-4 py-3">
        <div className="flex gap-2">
          <button
            onClick={handleTranslate}
            disabled={isTranslating}
            className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
              showTranslation
                ? 'bg-primary-600 text-white hover:bg-primary-700'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            } disabled:opacity-50 disabled:cursor-not-allowed`}
          >
            {isTranslating && <Loader2 size={16} className="animate-spin" />}
            {!isTranslating && <Languages size={16} />}
            {isTranslating ? '翻译中...' : showTranslation ? '显示原文' : '翻译成中文'}
          </button>

          <button
            onClick={handleDownload}
            className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium bg-gray-100 text-gray-700 hover:bg-gray-200 transition-colors"
          >
            <Download size={16} />
            下载PDF
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto p-6">
        {showTranslation ? (
          <div className="max-w-4xl mx-auto bg-white rounded-lg shadow-sm p-8">
            {/* Show streaming progress indicator */}
            {isTranslating && (
              <div className="mb-4 p-4 bg-gradient-to-r from-blue-50 to-primary-50 border border-blue-200 rounded-lg">
                <div className="flex items-center gap-3">
                  <Loader2 className="w-5 h-5 animate-spin text-primary-600" />
                  <div>
                    <p className="text-sm text-gray-900 font-medium">
                      ⚡ 实时翻译中... 边翻译边显示
                    </p>
                    <p className="mt-0.5 text-xs text-gray-600">
                      翻译内容正在逐字生成，无需等待
                    </p>
                  </div>
                </div>
              </div>
            )}
            
            {/* Display streamed or cached translation */}
            <div className="prose prose-sm max-w-none">
              <div className="whitespace-pre-wrap">
                {isTranslating || streamedTranslation ? streamedTranslation : content?.translated_text}
              </div>
            </div>
            
            {/* Cursor for streaming effect */}
            {isTranslating && (
              <span className="inline-block w-2 h-4 bg-primary-600 animate-pulse ml-1"></span>
            )}
          </div>
        ) : (
          <div className="h-full flex items-center justify-center">
            <iframe
              src={reportApi.getPDF(reportId)}
              className="w-full h-full border-0 rounded-lg shadow-sm bg-white"
              title="PDF Viewer"
            />
          </div>
        )}
      </div>
    </div>
  )
}

export default PDFViewer
