import { useState } from 'react'
import { Folder, Upload, CheckCircle, XCircle, Loader2 } from 'lucide-react'
import { useMutation } from '@tanstack/react-query'
import { batchApi } from '@/services/api'

function BatchIngestion() {
  const [folderPath, setFolderPath] = useState('')
  const [jobId, setJobId] = useState<string | null>(null)

  const ingestMutation = useMutation({
    mutationFn: (path: string) => batchApi.ingestFolder(path),
    onSuccess: (data) => {
      setJobId(data.job_id)
    },
  })

  const handleIngest = () => {
    if (!folderPath.trim()) return
    ingestMutation.mutate(folderPath.trim())
  }

  return (
    <div className="space-y-6">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          <Folder className="inline w-4 h-4 mr-1" />
          文件夹路径
        </label>
        <input
          type="text"
          className="input"
          placeholder="例如: e:\MyWealthLifeProject\OverseasAnalystReport\2026-01-19-New"
          value={folderPath}
          onChange={(e) => setFolderPath(e.target.value)}
          disabled={ingestMutation.isPending}
        />
        <p className="mt-1 text-sm text-gray-500">
          输入包含PDF研报文件的文件夹完整路径
        </p>
      </div>

      <button
        onClick={handleIngest}
        disabled={!folderPath.trim() || ingestMutation.isPending}
        className="btn-primary w-full disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {ingestMutation.isPending ? (
          <>
            <Loader2 className="inline w-4 h-4 mr-2 animate-spin" />
            处理中...
          </>
        ) : (
          <>
            <Upload className="inline w-4 h-4 mr-2" />
            开始导入
          </>
        )}
      </button>

      {/* Status Messages */}
      {ingestMutation.isSuccess && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <CheckCircle className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-medium text-green-900">
                导入任务已创建
              </p>
              <p className="text-sm text-green-700 mt-1">
                任务ID: {jobId}
              </p>
              <p className="text-xs text-green-600 mt-1">
                系统正在后台处理,请稍后在首页查看导入的研报
              </p>
            </div>
          </div>
        </div>
      )}

      {ingestMutation.isError && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <XCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-medium text-red-900">
                导入失败
              </p>
              <p className="text-sm text-red-700 mt-1">
                {(ingestMutation.error as any)?.message || '请检查文件夹路径是否正确'}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default BatchIngestion
