import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import BatchIngestion from '@/components/BatchIngestion'
import Mega7Export from '@/components/Mega7Export'

function SettingsPage() {
  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center gap-4">
            <Link
              to="/"
              className="flex items-center gap-2 text-gray-600 hover:text-gray-900 transition-colors"
            >
              <ArrowLeft size={20} />
              <span>返回</span>
            </Link>
            <h1 className="text-2xl font-bold text-gray-900">
              设置
            </h1>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="space-y-8">
          {/* Mega7 Export Section */}
          <section className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">
              美股七姐妹研报导出 🚀
            </h2>
            <p className="text-gray-600 mb-6">
              上传包含PDF的ZIP文件，系统会自动筛选美股七姐妹相关研报，使用AI提取结构化信息
            </p>
            <Mega7Export />
          </section>

          {/* Batch Ingestion Section */}
          <section className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">
              批量导入研报
            </h2>
            <p className="text-gray-600 mb-6">
              选择包含研报PDF文件的文件夹进行批量导入和处理
            </p>
            <BatchIngestion />
          </section>

          {/* API Configuration Section */}
          <section className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">
              API配置
            </h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  OpenAI API Key
                </label>
                <input
                  type="password"
                  className="input"
                  placeholder="sk-..."
                  disabled
                />
                <p className="mt-1 text-sm text-gray-500">
                  请在后端 .env 文件中配置
                </p>
              </div>
            </div>
          </section>
        </div>
      </main>
    </div>
  )
}

export default SettingsPage
