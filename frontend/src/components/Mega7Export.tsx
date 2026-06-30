import { useState, useEffect } from 'react'
import { Upload, Download, Settings, Loader2, CheckCircle, XCircle, FileText } from 'lucide-react'
import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

interface TaskStatus {
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled'
  total: number
  processed: number
  matched: number
  failed: number
  started_at?: string
  completed_at?: string
  error?: string
  folder_path?: string
}

interface KeywordConfig {
  [key: string]: string[]
}

function Mega7Export() {
  const [showKeywordConfig, setShowKeywordConfig] = useState(false)
  const [keywords, setKeywords] = useState<KeywordConfig>({})
  const [processing, setProcessing] = useState(false)
  const [taskId, setTaskId] = useState<string | null>(null)
  const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null)
  const [exporting, setExporting] = useState(false)
  const [folderPath, setFolderPath] = useState('')
  const [showProcessingModal, setShowProcessingModal] = useState(false)
  const [notifiedTaskId, setNotifiedTaskId] = useState<string | null>(null)
  const [testingAI, setTestingAI] = useState(false)
  const [aiTestResult, setAiTestResult] = useState<{ ok: boolean; message?: string; error?: string; model?: string } | null>(null)

  // Load keyword configuration and restore task state
  useEffect(() => {
    loadKeywords()
    
    // Restore task state from localStorage
    const savedTaskId = localStorage.getItem('mega7_current_task')
    if (savedTaskId) {
      setTaskId(savedTaskId)
      setShowProcessingModal(true)
      pollTaskStatus(savedTaskId)
    }
  }, [])

  // Poll task status
  useEffect(() => {
    if (!taskId) return
    if (taskStatus && ['completed', 'cancelled', 'failed'].includes(taskStatus.status)) return

    // Fetch immediately, then keep polling
    pollTaskStatus(taskId)
    const interval = setInterval(() => {
      pollTaskStatus(taskId)
    }, 2000)
    return () => clearInterval(interval)
  }, [taskId, taskStatus?.status])

  const loadKeywords = async () => {
    try {
      const response = await axios.get(`${API_URL}/api/mega7/config`)
      setKeywords(response.data.keywords)
    } catch (error) {
      console.error('Failed to load keywords:', error)
    }
  }

  const saveKeywords = async () => {
    try {
      await axios.post(`${API_URL}/api/mega7/config`, keywords)
      alert('关键字配置已保存！')
    } catch (error) {
      console.error('Failed to save keywords:', error)
      alert('保存失败，请重试')
    }
  }

  const handleTestAI = async () => {
    setTestingAI(true)
    setAiTestResult(null)
    try {
      const response = await axios.get(`${API_URL}/api/mega7/health/openai`)
      setAiTestResult(response.data)
    } catch (error: any) {
      setAiTestResult({
        ok: false,
        error: error.response?.data?.error || error.message || 'Unknown error',
      })
    } finally {
      setTestingAI(false)
    }
  }

  const handleStartProcessing = async () => {
    if (!folderPath.trim()) {
      alert('请输入文件夹路径')
      return
    }

    setProcessing(true)
    setTaskStatus(null)
    setTaskId(null)
    setNotifiedTaskId(null)
    setShowProcessingModal(true)

    try {
      const response = await axios.post(`${API_URL}/api/mega7/process`, null, {
        params: {
          folder_path: folderPath,
        },
      })

      const newTaskId = response.data.task_id
      setTaskId(newTaskId)
      
      // Save task ID to localStorage
      localStorage.setItem('mega7_current_task', newTaskId)
      
    } catch (error: any) {
      console.error('Processing failed:', error)
      alert(error.response?.data?.detail || '处理失败，请检查文件夹路径')
      setShowProcessingModal(false)
    } finally {
      setProcessing(false)
    }
  }

  const handleCancelProcessing = async () => {
    if (!taskId) return

    try {
      await axios.post(`${API_URL}/api/mega7/cancel/${taskId}`)
      alert('已请求取消处理')
    } catch (error) {
      console.error('Cancel failed:', error)
    }
  }

  const pollTaskStatus = async (id: string) => {
    try {
      const response = await axios.get(`${API_URL}/api/mega7/status/${id}`)
      setTaskStatus(response.data)
      
      // Clear localStorage when task is completed, cancelled, or failed
      if (['completed', 'cancelled', 'failed'].includes(response.data.status)) {
        localStorage.removeItem('mega7_current_task')
      }
    } catch (error) {
      console.error('Failed to poll status:', error)
      // If task not found, clear localStorage
      localStorage.removeItem('mega7_current_task')
      setShowProcessingModal(false)
    }
  }

  useEffect(() => {
    if (!taskStatus) return
    if (['completed', 'cancelled', 'failed'].includes(taskStatus.status)) {
      setShowProcessingModal(false)
    }
  }, [taskStatus])

  useEffect(() => {
    if (!taskId || !taskStatus) return
    if (taskStatus.status === 'completed' && taskStatus.matched === 0 && notifiedTaskId !== taskId) {
      alert('处理完成，但未匹配到任何 Mega7 关键词的研报。请检查关键字配置或研报内容。')
      setNotifiedTaskId(taskId)
    }
  }, [taskId, taskStatus, notifiedTaskId])

  const handleExport = async () => {
    setExporting(true)
    try {
      const response = await axios.get(`${API_URL}/api/mega7/export`, {
        responseType: 'blob',
      })

      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `mega7_reports_${new Date().getTime()}.json`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (error) {
      console.error('Export failed:', error)
      alert('导出失败，请重试')
    } finally {
      setExporting(false)
    }
  }

  const updateKeyword = (stock: string, index: number, value: string) => {
    setKeywords({
      ...keywords,
      [stock]: keywords[stock].map((kw, i) => (i === index ? value : kw)),
    })
  }

  const addKeyword = (stock: string) => {
    setKeywords({
      ...keywords,
      [stock]: [...keywords[stock], ''],
    })
  }

  const removeKeyword = (stock: string, index: number) => {
    setKeywords({
      ...keywords,
      [stock]: keywords[stock].filter((_, i) => i !== index),
    })
  }

  const getStatusIcon = () => {
    if (!taskStatus) return null
    
    switch (taskStatus.status) {
      case 'processing':
        return <Loader2 className="w-5 h-5 animate-spin text-blue-600" />
      case 'completed':
        return <CheckCircle className="w-5 h-5 text-green-600" />
      case 'cancelled':
        return <XCircle className="w-5 h-5 text-yellow-600" />
      case 'failed':
        return <XCircle className="w-5 h-5 text-red-600" />
      default:
        return null
    }
  }

  const getStatusText = () => {
    if (!taskStatus) return ''
    
    switch (taskStatus.status) {
      case 'pending':
        return '等待处理...'
      case 'processing':
        return `处理中：${taskStatus.processed}/${taskStatus.total} (匹配: ${taskStatus.matched})`
      case 'completed':
        return `完成！匹配 ${taskStatus.matched} 份研报`
      case 'cancelled':
        return `已取消 - 已处理 ${taskStatus.processed}/${taskStatus.total}，匹配 ${taskStatus.matched} 份`
      case 'failed':
        return `失败：${taskStatus.error}`
      default:
        return ''
    }
  }

  const getProgressPercentage = () => {
    if (!taskStatus || taskStatus.total === 0) return 0
    return Math.round((taskStatus.processed / taskStatus.total) * 100)
  }

  return (
    <div className="space-y-6">
      {showProcessingModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-lg">
            <div className="flex items-center gap-2 text-gray-900">
              <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
              <h3 className="text-lg font-semibold">正在导入...</h3>
            </div>
            <p className="mt-2 text-sm text-gray-600">
              {taskStatus ? getStatusText() : '正在创建任务，请稍候...'}
            </p>
            <div className="mt-4 w-full rounded-full bg-gray-200 h-2">
              <div
                className="h-2 rounded-full bg-primary-600 transition-all duration-300"
                style={{ width: `${getProgressPercentage()}%` }}
              />
            </div>
            <div className="mt-4 flex justify-end gap-2">
              <button
                onClick={handleCancelProcessing}
                disabled={!taskId || taskStatus?.status === 'completed' || taskStatus?.status === 'cancelled' || taskStatus?.status === 'failed'}
                className="px-4 py-2 rounded-lg border border-gray-300 text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                取消
              </button>
            </div>
            <p className="mt-3 text-xs text-gray-500">导入完成前将无法操作页面。</p>
          </div>
        </div>
      )}
      {/* Keyword Configuration */}
      <div className="border-t border-gray-200 pt-6">
        <button
          onClick={() => setShowKeywordConfig(!showKeywordConfig)}
          className="flex items-center gap-2 text-primary-600 hover:text-primary-700 font-medium"
        >
          <Settings size={20} />
          {showKeywordConfig ? '隐藏' : '显示'}关键字配置
        </button>


        <div className="mt-4 flex items-center gap-3">
          <button onClick={handleTestAI} disabled={testingAI} className="btn-primary">
            {testingAI ? (
              <>
                <Loader2 size={16} className="animate-spin" />
                ?????..
              </>
            ) : (
              <>
                <CheckCircle size={16} />
                ???AI??
              </>
            )}
          </button>
          {aiTestResult && (
            <span className={`text-sm ${aiTestResult.ok ? 'text-green-700' : 'text-red-600'}`}>
              {aiTestResult.ok ? `OK (${aiTestResult.model || ''}) ${aiTestResult.message || ''}` : `Failed: ${aiTestResult.error || ''}`}
            </span>
          )}
        </div>
        {showKeywordConfig && (
          <div className="mt-4 space-y-4">
            {Object.entries(keywords).map(([stock, kws]) => (
              <div key={stock} className="p-4 border border-gray-200 rounded-lg">
                <h4 className="font-semibold text-gray-900 mb-2">{stock}</h4>
                <div className="space-y-2">
                  {kws.map((kw, index) => (
                    <div key={index} className="flex gap-2">
                      <input
                        type="text"
                        value={kw}
                        onChange={(e) => updateKeyword(stock, index, e.target.value)}
                        className="flex-1 input text-sm"
                        placeholder="关键字"
                      />
                      <button
                        onClick={() => removeKeyword(stock, index)}
                        className="px-3 py-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                      >
                        删除
                      </button>
                    </div>
                  ))}
                  <button
                    onClick={() => addKeyword(stock)}
                    className="text-sm text-primary-600 hover:text-primary-700"
                  >
                    + 添加关键字
                  </button>
                </div>
              </div>
            ))}
            <button onClick={saveKeywords} className="btn-primary">
              保存关键字配置
            </button>
          </div>
        )}
      </div>

      {/* Folder Path Input Section */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          文件夹路径
        </label>
        <input
          type="text"
          value={folderPath}
          onChange={(e) => setFolderPath(e.target.value)}
          placeholder="例如: e:\MyWealthLifeProject\OverseasAnalystReport\2026-01-19-New"
          className="input w-full mb-3"
          disabled={processing || (taskStatus?.status === 'processing')}
        />
        <div className="flex gap-2">
          <button
            onClick={handleStartProcessing}
            disabled={processing || !folderPath.trim() || (taskStatus?.status === 'processing')}
            className="btn-primary"
          >
            {processing ? (
              <>
                <Loader2 size={20} className="animate-spin" />
                启动中...
              </>
            ) : (
              <>
                <Upload size={20} />
                开始导入
              </>
            )}
          </button>
          
          {taskStatus?.status === 'processing' && (
            <button
              onClick={handleCancelProcessing}
              className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
            >
              取消处理
            </button>
          )}
        </div>
        <p className="mt-2 text-sm text-gray-500">
          输入包含PDF研报文件的文件夹路径，系统会自动筛选美股七姐妹相关研报
        </p>
      </div>

      {/* Task Status */}
      {taskStatus && (
        <div className="p-4 border border-gray-200 rounded-lg bg-gray-50">
          <div className="flex items-center gap-3 mb-3">
            {getStatusIcon()}
            <span className="font-medium text-gray-900">{getStatusText()}</span>
          </div>

          {taskStatus.status === 'processing' && (
            <div className="space-y-2">
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${getProgressPercentage()}%` }}
                />
              </div>
              <p className="text-sm text-gray-600">
                {getProgressPercentage()}% - 正在使用AI分析研报内容...
              </p>
            </div>
          )}

          {(taskStatus.status === 'completed' || taskStatus.status === 'cancelled') && (
            <div className="mt-3 space-y-2">
              <div className="flex items-center gap-4 text-sm text-gray-600">
                <span>总计: {taskStatus.total}</span>
                <span>已处理: {taskStatus.processed}</span>
                <span className="text-green-600 font-medium">匹配: {taskStatus.matched}</span>
                {taskStatus.failed > 0 && (
                  <span className="text-red-600">失败: {taskStatus.failed}</span>
                )}
              </div>
              <button onClick={handleExport} className="btn-primary mt-4" disabled={exporting}>
                {exporting ? (
                  <>
                    <Loader2 size={16} className="animate-spin" />
                    导出中...
                  </>
                ) : (
                  <>
                    <Download size={16} />
                    导出 mega7_report.json
                  </>
                )}
              </button>
            </div>
          )}
        </div>
      )}

      {/* Info */}
      <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <div className="flex gap-3">
          <FileText className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-blue-900">
            <p className="font-medium mb-1">美股七姐妹 (Magnificent 7)</p>
            <p className="text-blue-700">
              AAPL (Apple) · MSFT (Microsoft) · GOOGL (Alphabet) · AMZN (Amazon) · 
              NVDA (NVIDIA) · META (Meta) · TSLA (Tesla)
            </p>
            <p className="mt-2 text-blue-700">
              系统会自动识别包含这些关键字的研报，使用AI提取结构化信息，并保存到独立的 mega7 数据库。
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Mega7Export
