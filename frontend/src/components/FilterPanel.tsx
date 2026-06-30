import { Calendar } from 'lucide-react'

interface FilterPanelProps {
  filters: {
    stock_code: string
    industry: string
    broker: string
    date_from: string
    date_to: string
  }
  onChange: (filters: any) => void
}

function FilterPanel({ filters, onChange }: FilterPanelProps) {
  const handleChange = (key: string, value: string) => {
    onChange({ ...filters, [key]: value })
  }

  const brokers = [
    'Goldman Sachs',
    'Morgan Stanley',
    'JPMorgan',
    'UBS',
    'CITI',
    'BofA Securities',
    'Barclays',
    'Nomura',
    'CLSA',
    'Bernstein',
  ]

  const industries = [
    'Technology',
    'Healthcare',
    'Finance',
    'Energy',
    'Consumer',
    'Industrial',
    'Materials',
    'Utilities',
  ]

  return (
    <div className="bg-white rounded-lg shadow-md p-6 space-y-6">
      <h3 className="text-lg font-semibold text-gray-900">筛选条件</h3>

      {/* Stock Code */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          股票代码
        </label>
        <input
          type="text"
          className="input text-sm"
          placeholder="例如: 0700.HK"
          value={filters.stock_code}
          onChange={(e) => handleChange('stock_code', e.target.value)}
        />
      </div>

      {/* Broker */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          券商
        </label>
        <select
          className="input text-sm"
          value={filters.broker}
          onChange={(e) => handleChange('broker', e.target.value)}
        >
          <option value="">全部券商</option>
          {brokers.map((broker) => (
            <option key={broker} value={broker}>
              {broker}
            </option>
          ))}
        </select>
      </div>

      {/* Industry */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          行业
        </label>
        <select
          className="input text-sm"
          value={filters.industry}
          onChange={(e) => handleChange('industry', e.target.value)}
        >
          <option value="">全部行业</option>
          {industries.map((industry) => (
            <option key={industry} value={industry}>
              {industry}
            </option>
          ))}
        </select>
      </div>

      {/* Date Range */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          <Calendar className="inline h-4 w-4 mr-1" />
          日期范围
        </label>
        <div className="space-y-2">
          <input
            type="date"
            className="input text-sm"
            value={filters.date_from}
            onChange={(e) => handleChange('date_from', e.target.value)}
          />
          <input
            type="date"
            className="input text-sm"
            value={filters.date_to}
            onChange={(e) => handleChange('date_to', e.target.value)}
          />
        </div>
      </div>

      {/* Reset Button */}
      <button
        onClick={() =>
          onChange({
            stock_code: '',
            industry: '',
            broker: '',
            date_from: '',
            date_to: '',
          })
        }
        className="w-full btn-secondary text-sm"
      >
        重置筛选
      </button>
    </div>
  )
}

export default FilterPanel
