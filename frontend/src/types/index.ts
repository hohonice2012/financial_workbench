export interface Report {
  id: string
  filename: string
  title?: string
  title_original?: string
  title_zh?: string
  broker?: string
  stock_codes: string[]
  company_name?: string
  report_date?: string
  page_count?: number
  file_path?: string
  file_size?: number
  status?: string
  summary?: string
  bookmarked?: boolean
  created_at: string
  updated_at: string
}

export interface ReportContent {
  id?: string
  report_id: string
  full_text: string
  summary?: string
  translated_text?: string
  key_points?: Record<string, unknown>
}

export interface ReportBlock {
  id: string
  page_number: number
  block_index: number
  block_type: 'heading' | 'text' | 'figure' | 'page_image' | 'table' | string
  bbox?: number[]
  content?: string
  content_md?: string
  content_zh_md?: string
  asset_id?: string
  asset_url?: string
  meta?: Record<string, unknown>
}

export interface StructuredReport {
  report_id: string
  diagnostics: {
    pages: number
    scanned_pages: number
    text_blocks: number
    image_blocks: number
    is_image_pdf: boolean
  }
  blocks: ReportBlock[]
}

export interface SearchHit {
  report_id: string
  report_title: string
  page_start?: number
  content: string
  score: number
}

export interface ChatSession {
  id: string
  report_id?: string
  report_ids?: string[]
  scope?: string
  created_at?: string
}

export interface ChatMessage {
  id: string
  session_id?: string
  role: 'user' | 'assistant'
  content: string
  created_at?: string
}

export interface BatchJob {
  id: string
  type: string
  status: 'queued' | 'running' | 'succeeded' | 'failed' | 'canceled' | 'pending' | 'processing' | 'completed'
  current_item?: string
  total?: number
  processed?: number
  failed?: number
  skipped?: number
  total_files?: number
  processed_files?: number
  failed_files?: number
  error?: string
  created_at: string
  completed_at?: string
}

export interface Note {
  id: string
  title: string
  content_md: string
  status: string
  reports: Array<{ report_id: string; quote_text?: string; page_number?: number }>
  updated_at: string
}

export interface Tag {
  id: string
  name: string
  color: string
  type: string
}

export interface SyncSource {
  id: string
  type: string
  name: string
  config: Record<string, unknown>
  enabled: boolean
  last_synced_at?: string
}

export interface FeishuFolder {
  name: string
  folder_token: string
  url: string
}

export interface FeishuFile {
  source_file_id: string
  name: string
  path: string
  type: string
  size?: number
  modified_at?: string
  downloadable: boolean
}

export interface SearchFilters {
  q?: string
  stock_code?: string
  industry?: string
  broker?: string
  date_from?: string
  date_to?: string
}

export interface SearchResult {
  total?: number
  results?: Report[]
  hits?: SearchHit[]
  skip?: number
  limit?: number
}
