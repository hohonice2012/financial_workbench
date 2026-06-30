import { useState } from 'react'
import { Link } from 'react-router-dom'
import SearchBar from '@/components/SearchBar'
import FilterPanel from '@/components/FilterPanel'
import ReportGrid from '@/components/ReportGrid'
import { Settings } from 'lucide-react'

function HomePage() {
  const [searchQuery, setSearchQuery] = useState('')
  const [filters, setFilters] = useState({
    stock_code: '',
    industry: '',
    broker: '',
    date_from: '',
    date_to: '',
  })

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex justify-between items-center">
            <h1 className="text-2xl font-bold text-gray-900">
              研报工作台
            </h1>
            <Link
              to="/settings"
              className="flex items-center gap-2 text-gray-600 hover:text-gray-900 transition-colors"
            >
              <Settings size={20} />
              <span>设置</span>
            </Link>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Search Bar */}
        <div className="mb-8">
          <SearchBar
            value={searchQuery}
            onChange={setSearchQuery}
            onSearch={(query) => {
              console.log('Search:', query)
              // Search will be implemented
            }}
          />
        </div>

        {/* Filter and Results */}
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
          {/* Filters */}
          <div className="lg:col-span-1">
            <FilterPanel
              filters={filters}
              onChange={setFilters}
            />
          </div>

          {/* Report Grid */}
          <div className="lg:col-span-3">
            <ReportGrid
              searchQuery={searchQuery}
              filters={filters}
            />
          </div>
        </div>
      </main>
    </div>
  )
}

export default HomePage
