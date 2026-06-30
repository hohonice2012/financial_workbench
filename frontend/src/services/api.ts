import axios from 'axios'
import type { BatchJob, ChatMessage, ChatSession, FeishuFile, FeishuFolder, Note, Report, ReportContent, SearchHit, StructuredReport, SyncSource, Tag } from '@/types'

const API_BASE_URL = import.meta.env.VITE_API_URL || ''

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 600000,
})

export const reportApi = {
  list: async (params: { q?: string; skip?: number; limit?: number; stock_code?: string; broker?: string }) => {
    const { data } = await api.get<{ total: number; reports: Report[] }>('/api/reports/', { params })
    return data
  },
  get: async (id: string) => {
    const { data } = await api.get<Report>(`/api/reports/${id}`)
    return data
  },
  getContent: async (id: string) => {
    const { data } = await api.get<ReportContent>(`/api/reports/${id}/content`)
    return data
  },
  getStructured: async (id: string, rebuild = false) => {
    const { data } = await api.get<StructuredReport>(`/api/reports/${id}/structured`, { params: { rebuild } })
    return data
  },
  rebuildStructured: async (id: string) => {
    const { data } = await api.post<{ diagnostics: StructuredReport['diagnostics'] }>(`/api/reports/${id}/structured/rebuild`)
    return data
  },
  translate: async (id: string) => {
    const { data } = await api.post<{ translated_text: string }>(`/api/reports/${id}/translate`, undefined, { timeout: 600000 })
    return data
  },
  translateStep: async (id: string, maxChunks = 1) => {
    const { data } = await api.post<{ translated_text: string; processed: number; total: number; done: boolean }>(
      `/api/reports/${id}/translate-step`,
      undefined,
      { params: { max_chunks: maxChunks }, timeout: 180000 },
    )
    return data
  },
  visionTranslateStep: async (id: string, maxBlocks = 1) => {
    const { data } = await api.post<{ processed: number; processed_now: number; total: number; done: boolean; blocks: StructuredReport['blocks'] }>(
      `/api/reports/${id}/vision-translate-step`,
      undefined,
      { params: { max_blocks: maxBlocks }, timeout: 240000 },
    )
    return data
  },
  translateTitle: async (id: string) => {
    const { data } = await api.post<Report>(`/api/reports/${id}/translate-title`, undefined, { timeout: 180000 })
    return data
  },
  translateMissingTitles: async (limit = 30) => {
    const { data } = await api.post<{ updated: number; errors: Array<{ report_id: string; error: string }>; reports: Report[] }>(
      '/api/reports/translate-missing-titles',
      undefined,
      { params: { limit }, timeout: 300000 },
    )
    return data
  },
  summarize: async (id: string) => {
    const { data } = await api.post(`/api/reports/${id}/summarize`, undefined, { timeout: 300000 })
    return data
  },
  bookmark: async (id: string, markType = 'favorite') => {
    const { data } = await api.post(`/api/reports/${id}/bookmark`, { mark_type: markType })
    return data
  },
  getPDF: (id: string) => `${API_BASE_URL}/api/reports/${id}/pdf`,
}

export const searchApi = {
  search: async (query: string | object, filters: Record<string, unknown> = {}) => {
    const requestQuery = typeof query === 'string' ? query : String((query as { q?: string }).q || '')
    const requestFilters = typeof query === 'string' ? filters : query
    const { data } = await api.post<{ hits: SearchHit[] }>('/api/search', { query: requestQuery, filters: requestFilters, limit: 20 })
    return data
  },
  ask: async (query: string, filters: Record<string, unknown> = {}) => {
    const { data } = await api.post<{ answer: string; sources: SearchHit[] }>('/api/search/ask', { query, filters, limit: 8 })
    return data
  },
}

export const chatApi = {
  createSession: async (payload: string | { report_id?: string; report_ids?: string[]; scope?: string }) => {
    const body = typeof payload === 'string' ? { report_id: payload, scope: 'current_report' } : payload
    const { data } = await api.post<ChatSession>('/api/chat/sessions', body)
    return data
  },
  getMessages: async (sessionId: string) => {
    const { data } = await api.get<ChatMessage[]>(`/api/chat/sessions/${sessionId}/messages`)
    return data
  },
  sendMessage: async (sessionId: string, content: string) => {
    const { data } = await api.post<ChatMessage>(`/api/chat/sessions/${sessionId}/messages`, { content })
    return data
  },
}

export const batchApi = {
  ingestFolder: async (folderPath: string) => {
    const { data } = await api.post<{ job_id: string; status: string }>('/api/batch/ingest-folder', { folder_path: folderPath })
    return data
  },
}

export const jobApi = {
  list: async () => {
    const { data } = await api.get<BatchJob[]>('/api/jobs/')
    return data
  },
}

export const noteApi = {
  list: async () => {
    const { data } = await api.get<Note[]>('/api/notes/')
    return data
  },
  create: async (title: string, content_md = '') => {
    const { data } = await api.post<Note>('/api/notes/', { title, content_md })
    return data
  },
  update: async (id: string, title: string, content_md: string) => {
    const { data } = await api.patch<Note>(`/api/notes/${id}`, { title, content_md })
    return data
  },
  linkReport: async (noteId: string, reportId: string) => {
    const { data } = await api.post(`/api/notes/${noteId}/link-report`, { report_id: reportId })
    return data
  },
}

export const tagApi = {
  list: async () => {
    const { data } = await api.get<Tag[]>('/api/tags/')
    return data
  },
  create: async (name: string, color = '#0f766e') => {
    const { data } = await api.post<Tag>('/api/tags/', { name, color })
    return data
  },
}

export const syncApi = {
  listSources: async () => {
    const { data } = await api.get<SyncSource[]>('/api/sync-sources')
    return data
  },
  createSource: async (payload: { name: string; type: string; config: Record<string, unknown>; enabled: boolean }) => {
    const { data } = await api.post<SyncSource>('/api/sync-sources', payload)
    return data
  },
  runSource: async (id: string) => {
    const { data } = await api.post<{ job_id: string; status: string }>(`/api/sync-sources/${id}/run`)
    return data
  },
}

export const feishuApi = {
  folders: async () => {
    const { data } = await api.get<FeishuFolder[]>('/api/feishu/folders')
    return data
  },
  preview: async (folderToken: string, recursive = false, maxDepth = 2) => {
    const { data } = await api.post<{ files: FeishuFile[] }>('/api/feishu/preview', {
      folder_token: folderToken,
      recursive,
      max_depth: maxDepth,
    })
    return data
  },
  downloadSelected: async (files: FeishuFile[]) => {
    const { data } = await api.post<{ job_id: string; status: string; total: number }>('/api/feishu/download-selected', {
      files: files.map((file) => ({
        source_file_id: file.source_file_id,
        name: file.name,
        path: file.path,
      })),
    })
    return data
  },
  oauthStatus: async () => {
    const { data } = await api.get<{ authorized: boolean; expires_at?: number; has_refresh_token?: boolean }>('/api/feishu/oauth/status')
    return data
  },
  oauthStartUrl: () => `${API_BASE_URL}/api/feishu/oauth/start`,
}

export default api
