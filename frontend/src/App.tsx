import { useEffect, useMemo, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import {
  Bookmark,
  Bot,
  ChevronLeft,
  FileDown,
  FileText,
  FolderInput,
  FolderOpen,
  MessageSquareText,
  NotebookPen,
  RefreshCw,
  Search,
  Send,
  Settings,
  Sparkles,
  Tags,
  X,
} from 'lucide-react'
import { batchApi, chatApi, feishuApi, jobApi, noteApi, reportApi, searchApi } from '@/services/api'
import type { BatchJob, ChatMessage, ChatSession, FeishuFile, FeishuFolder, Note, Report, ReportBlock, ReportContent, SearchHit, StructuredReport } from '@/types'

type CenterTab = 'pdf' | 'text' | 'translation' | 'summary'
type RightTab = 'ai' | 'notes' | 'jobs' | 'related'
type ThemeName = 'apple' | 'finance'

const DEFAULT_FEISHU_FOLDERS: FeishuFolder[] = [
  {
    name: '红宝书HBS-每日晚11点-早8点更新',
    folder_token: 'TfP9fON5jlKrxPdvNTHcCNyrnJf',
    url: 'https://knolineban.feishu.cn/drive/folder/TfP9fON5jlKrxPdvNTHcCNyrnJf',
  },
  {
    name: '研报+音频电话会议-公司+行业+宏观策略',
    folder_token: 'To4NfhCRIlbwGRdBZoTcOoo6nlc',
    url: 'https://knolineban.feishu.cn/drive/folder/To4NfhCRIlbwGRdBZoTcOoo6nlc',
  },
  {
    name: '外资研报',
    folder_token: 'HAs0fSK3ClnkqbdQPf1c9IlvnBf',
    url: 'https://knolineban.feishu.cn/drive/folder/HAs0fSK3ClnkqbdQPf1c9IlvnBf',
  },
]

function reportTitle(report?: Report) {
  return report?.title_zh || report?.title_original || report?.title || report?.filename || '未选择研报'
}

function jobLabel(type: string) {
  if (type === 'feishu_selected_download') return '飞书选中文件下载'
  if (type === 'folder_ingestion') return '本地文件夹导入'
  if (type === 'feishu_sync') return '飞书同步'
  return type
}

function jobProgress(job: BatchJob) {
  const total = job.total || job.total_files || 0
  const done = (job.processed || job.processed_files || 0) + (job.failed || job.failed_files || 0) + (job.skipped || 0)
  return total ? Math.min(100, Math.round((done / total) * 100)) : 0
}

function jobStatusText(job: BatchJob) {
  if (job.status === 'queued') return '排队中'
  if (job.status === 'running' || job.status === 'processing') return '进行中'
  if (job.status === 'succeeded' || job.status === 'completed') return '已完成'
  if (job.status === 'failed') return '失败'
  return job.status
}

function App() {
  const [reports, setReports] = useState<Report[]>([])
  const [selectedReport, setSelectedReport] = useState<Report | null>(null)
  const [content, setContent] = useState<ReportContent | null>(null)
  const [structured, setStructured] = useState<StructuredReport | null>(null)
  const [query, setQuery] = useState('')
  const [broker, setBroker] = useState('')
  const [centerTab, setCenterTab] = useState<CenterTab>('pdf')
  const [rightTab, setRightTab] = useState<RightTab>('ai')
  const [toolsOpen, setToolsOpen] = useState(false)
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [theme, setTheme] = useState<ThemeName>(() => {
    const stored = window.localStorage.getItem('financial-workbench-theme')
    return stored === 'finance' ? 'finance' : 'apple'
  })
  const [jobs, setJobs] = useState<BatchJob[]>([])
  const [feishuFolders, setFeishuFolders] = useState<FeishuFolder[]>([])
  const [selectedFolderToken, setSelectedFolderToken] = useState('')
  const [currentFeishuFolderName, setCurrentFeishuFolderName] = useState('')
  const [feishuFolderStack, setFeishuFolderStack] = useState<FeishuFolder[]>([])
  const [feishuFiles, setFeishuFiles] = useState<FeishuFile[]>([])
  const [selectedFeishuIds, setSelectedFeishuIds] = useState<Set<string>>(new Set())
  const [selectedFeishuFiles, setSelectedFeishuFiles] = useState<Record<string, FeishuFile>>({})
  const [recursivePreview, setRecursivePreview] = useState(false)
  const [feishuBrowserOpen, setFeishuBrowserOpen] = useState(false)
  const [feishuAuthorized, setFeishuAuthorized] = useState(false)
  const [feishuStatus, setFeishuStatus] = useState('')
  const [feishuError, setFeishuError] = useState('')
  const [activeJobId, setActiveJobId] = useState('')
  const [jobsError, setJobsError] = useState('')
  const [notes, setNotes] = useState<Note[]>([])
  const [activeNote, setActiveNote] = useState<Note | null>(null)
  const [folderPath, setFolderPath] = useState('E:/MyWealthLifeProject/OverseasAnalystReport')
  const [chatSession, setChatSession] = useState<ChatSession | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [chatInput, setChatInput] = useState('')
  const [searchHits, setSearchHits] = useState<SearchHit[]>([])
  const [busy, setBusy] = useState<string | null>(null)
  const [readerError, setReaderError] = useState('')
  const [readerStatus, setReaderStatus] = useState('')
  const [titleStatus, setTitleStatus] = useState('')
  const [titleError, setTitleError] = useState('')

  const brokers = useMemo(() => Array.from(new Set(reports.map((item) => item.broker).filter(Boolean))) as string[], [reports])

  useEffect(() => {
    if (theme === 'finance') {
      document.documentElement.dataset.theme = 'finance'
    } else {
      document.documentElement.removeAttribute('data-theme')
    }
    window.localStorage.setItem('financial-workbench-theme', theme)
  }, [theme])

  async function loadReports(nextQuery = query) {
    const data = await reportApi.list({ q: nextQuery || undefined, broker: broker || undefined, limit: 100 })
    setReports(data.reports)
    setSelectedReport((current) => {
      if (current) return data.reports.find((report) => report.id === current.id) || current
      return data.reports[0] || null
    })
  }

  async function loadJobs() {
    try {
      setJobs(await jobApi.list())
      setJobsError('')
    } catch (error) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setJobsError(detail || (error instanceof Error ? error.message : '任务列表读取失败'))
    }
  }

  async function loadNotes() {
    const data = await noteApi.list()
    setNotes(data)
    setActiveNote((current) => current || data[0] || null)
  }

  useEffect(() => {
    loadReports()
    loadJobs()
    loadNotes()
    setFeishuFolders(DEFAULT_FEISHU_FOLDERS)
    setSelectedFolderToken(DEFAULT_FEISHU_FOLDERS[0].folder_token)
    setCurrentFeishuFolderName(DEFAULT_FEISHU_FOLDERS[0].name)
    feishuApi.folders()
      .then((folders) => {
        const nextFolders = folders.length ? folders : DEFAULT_FEISHU_FOLDERS
        setFeishuFolders(nextFolders)
      })
      .catch(() => {
        setFeishuFolders(DEFAULT_FEISHU_FOLDERS)
        setSelectedFolderToken(DEFAULT_FEISHU_FOLDERS[0].folder_token)
        setCurrentFeishuFolderName(DEFAULT_FEISHU_FOLDERS[0].name)
      })
    feishuApi.oauthStatus().then((status) => setFeishuAuthorized(status.authorized)).catch(() => setFeishuAuthorized(false))
  }, [])

  useEffect(() => {
    if (!selectedReport) return
    reportApi.getContent(selectedReport.id).then(setContent).catch(() => setContent(null))
    reportApi.getStructured(selectedReport.id).then(setStructured).catch(() => setStructured(null))
    chatApi.createSession({ report_id: selectedReport.id, scope: 'current_report' }).then((session) => {
      setChatSession(session)
      setMessages([])
    })
    searchApi.search(reportTitle(selectedReport), {}).then((data) => setSearchHits(data.hits)).catch(() => setSearchHits([]))
    setCenterTab('pdf')
    setReaderError('')
    setReaderStatus('')
  }, [selectedReport?.id])

  useEffect(() => {
    const hasActiveJob = jobs.some((job) => ['queued', 'running', 'pending', 'processing'].includes(job.status))
    if (!hasActiveJob && busy !== 'feishu-download') return
    const timer = window.setInterval(() => {
      loadJobs()
    }, 2000)
    return () => window.clearInterval(timer)
  }, [jobs, busy])

  async function ingestFolder() {
    setBusy('ingest')
    try {
      await batchApi.ingestFolder(folderPath)
      await loadJobs()
    } finally {
      setBusy(null)
    }
  }

  function isFeishuAuthError(error: unknown) {
    const response = (error as { response?: { status?: number; data?: { detail?: string } } })?.response
    const detail = response?.data?.detail || (error instanceof Error ? error.message : '')
    return response?.status === 401 || response?.status === 403 || /token|auth|授权|Forbidden/i.test(detail)
  }

  async function previewFeishuFolder(folderToken = selectedFolderToken, folderName = currentFeishuFolderName, retryAuth = true) {
    if (!folderToken) return false
    setBusy('feishu-preview')
    setFeishuError('')
    setFeishuFiles([])
    setSelectedFolderToken(folderToken)
    setCurrentFeishuFolderName(folderName)
    setFeishuStatus('正在读取飞书云盘目录...')
    try {
      const data = await feishuApi.preview(folderToken, recursivePreview, 2)
      setFeishuFiles(data.files)
      setFeishuStatus(`已读取 ${data.files.length} 个项目`)
      return true
    } catch (error) {
      if (retryAuth && isFeishuAuthError(error)) {
        setBusy(null)
        setFeishuAuthorized(false)
        const authorized = await ensureFeishuAuthorized()
        if (authorized) {
          return previewFeishuFolder(folderToken, folderName, false)
        }
      }
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setFeishuError(detail || (error instanceof Error ? error.message : '读取飞书目录失败'))
      setFeishuStatus('')
      return false
    } finally {
      setBusy(null)
    }
  }

  async function openFeishuFolder(file: FeishuFile) {
    if (file.type !== 'folder') return
    const currentRoot = feishuFolders.find((folder) => folder.folder_token === selectedFolderToken)
    setFeishuFolderStack((items) => [
      ...items,
      { name: currentFeishuFolderName || currentRoot?.name || '上级目录', folder_token: selectedFolderToken, url: '' },
    ])
    await previewFeishuFolder(file.source_file_id, file.name)
  }

  async function backFeishuFolder() {
    const parent = feishuFolderStack[feishuFolderStack.length - 1]
    if (!parent) return
    setFeishuFolderStack((items) => items.slice(0, -1))
    await previewFeishuFolder(parent.folder_token, parent.name)
  }

  async function ensureFeishuAuthorized() {
    const current = await feishuApi.oauthStatus().catch(() => ({ authorized: false }))
    if (current.authorized) {
      setFeishuAuthorized(true)
      return true
    }
    setFeishuStatus('需要先完成飞书授权，授权成功后会继续打开云盘内容。')
    setFeishuError('')
    const authWindow = window.open(feishuApi.oauthStartUrl(), '_blank', 'width=960,height=720')
    for (let index = 0; index < 120; index += 1) {
      await new Promise((resolve) => window.setTimeout(resolve, 1000))
      const status = await feishuApi.oauthStatus().catch(() => ({ authorized: false }))
      if (status.authorized) {
        authWindow?.close()
        setFeishuAuthorized(true)
        setFeishuStatus('飞书授权成功，正在打开云盘内容...')
        return true
      }
      if (authWindow?.closed && index > 2) break
    }
    setFeishuAuthorized(false)
    setFeishuError('飞书授权未完成，请重新点击“查看云盘内容”。')
    setFeishuStatus('')
    return false
  }

  async function openFeishuBrowser() {
    const authorized = await ensureFeishuAuthorized()
    if (!authorized) return
    setToolsOpen(false)
    setFeishuBrowserOpen(true)
    await previewFeishuFolder()
  }

  async function downloadSelectedFeishu() {
    const selected = Object.values(selectedFeishuFiles).filter((file) => file.downloadable)
    if (!selected.length) return
    setBusy('feishu-download')
    setFeishuError('')
    setFeishuStatus(`正在创建下载任务：${selected.length} 个 PDF...`)
    try {
      const job = await feishuApi.downloadSelected(selected)
      setActiveJobId(job.job_id)
      setRightTab('jobs')
      setFeishuStatus(`已创建下载任务：${selected.length} 个 PDF，可在右侧任务面板查看进度。`)
      setSelectedFeishuIds(new Set())
      setSelectedFeishuFiles({})
      await loadJobs()
    } catch (error) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setFeishuError(detail || (error instanceof Error ? error.message : '创建下载任务失败'))
      setRightTab('jobs')
    } finally {
      setBusy(null)
    }
  }

  async function translateSelected() {
    if (!selectedReport) return
    if (structured?.diagnostics.is_image_pdf) {
      await visionTranslateSelected()
      return
    }
    setBusy('translate')
    setReaderError('')
    setReaderStatus('正在准备分块翻译...')
    setCenterTab('translation')
    try {
      let done = false
      while (!done) {
        const data = await reportApi.translateStep(selectedReport.id, 1)
        done = data.done
        setContent((current) => current ? { ...current, translated_text: data.translated_text } : current)
        setReaderStatus(done ? '' : `正在翻译 ${data.processed}/${data.total}，已完成内容会自动保存...`)
      }
      setReaderStatus('')
    } catch (error) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setReaderError(detail || (error instanceof Error ? error.message : '翻译失败'))
      setCenterTab('translation')
    } finally {
      setBusy(null)
    }
  }

  async function visionTranslateSelected() {
    if (!selectedReport) return
    setBusy('vision-translate')
    setReaderError('')
    setReaderStatus('正在识别图片页并生成中文 Markdown...')
    setCenterTab('translation')
    try {
      let done = false
      while (!done) {
        const data = await reportApi.visionTranslateStep(selectedReport.id, 1)
        done = data.done
        setStructured((current) => current ? { ...current, blocks: data.blocks } : current)
        setReaderStatus(done ? '' : `正在视觉识别 ${data.processed}/${data.total}，已完成页面会自动保存...`)
      }
      setReaderStatus('')
    } catch (error) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setReaderError(detail || (error instanceof Error ? error.message : '视觉识别失败'))
      setCenterTab('translation')
    } finally {
      setBusy(null)
    }
  }

  async function translateMissingTitles() {
    setBusy('titles')
    setTitleStatus('正在补全中文标题...')
    setTitleError('')
    try {
      const data = await reportApi.translateMissingTitles(50)
      await loadReports()
      setTitleStatus(data.updated ? `已补全 ${data.updated} 个中文标题` : '没有需要补全的标题')
      if (data.errors.length) setTitleError(`${data.errors.length} 个标题翻译失败，可稍后重试`)
    } catch (error) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setTitleError(detail || (error instanceof Error ? error.message : '标题翻译失败'))
      setTitleStatus('')
    } finally {
      setBusy(null)
    }
  }

  async function rebuildStructure() {
    if (!selectedReport) return
    setBusy('structure')
    setReaderError('')
    setReaderStatus('正在重建 PDF 结构...')
    try {
      await reportApi.rebuildStructured(selectedReport.id)
      setStructured(await reportApi.getStructured(selectedReport.id))
      setReaderStatus('')
    } catch (error) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setReaderError(detail || (error instanceof Error ? error.message : '结构化解析失败'))
    } finally {
      setBusy(null)
    }
  }

  async function summarizeSelected() {
    if (!selectedReport) return
    setBusy('summary')
    setReaderError('')
    setReaderStatus('正在生成结构化摘要...')
    try {
      await reportApi.summarize(selectedReport.id)
      setContent(await reportApi.getContent(selectedReport.id))
      await loadReports()
      setCenterTab('summary')
      setReaderStatus('')
    } catch (error) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setReaderError(detail || (error instanceof Error ? error.message : '摘要生成失败'))
      setCenterTab('summary')
    } finally {
      setBusy(null)
    }
  }

  async function sendMessage(text = chatInput) {
    if (!chatSession || !text.trim()) return
    const userMessage: ChatMessage = { id: `local-${Date.now()}`, role: 'user', content: text.trim() }
    setMessages((items) => [...items, userMessage])
    setChatInput('')
    setBusy('chat')
    try {
      const answer = await chatApi.sendMessage(chatSession.id, text.trim())
      setMessages((items) => [...items, answer])
    } finally {
      setBusy(null)
    }
  }

  async function createOrUpdateNote() {
    if (!activeNote) {
      const note = await noteApi.create('新的投研笔记', '')
      setActiveNote(note)
      await loadNotes()
      return
    }
    const updated = await noteApi.update(activeNote.id, activeNote.title, activeNote.content_md)
    setActiveNote(updated)
    await loadNotes()
  }

  async function linkCurrentReport() {
    if (!activeNote || !selectedReport) return
    await noteApi.linkReport(activeNote.id, selectedReport.id)
    await loadNotes()
  }

  function renderBlock(block: ReportBlock) {
    if ((block.block_type === 'figure' || block.block_type === 'page_image') && block.asset_url) {
      return (
        <figure className={`document-asset ${block.block_type}`} key={block.id}>
          {block.content_zh_md && (
            <div className="vision-markdown">
              <ReactMarkdown>{block.content_zh_md}</ReactMarkdown>
            </div>
          )}
          <img src={block.asset_url} alt={`Page ${block.page_number}`} />
          <figcaption>
            第 {block.page_number} 页{block.block_type === 'page_image' ? '图片版页面，当前需要 OCR/视觉解析后才能提取文字。' : '图表/图片'}
          </figcaption>
        </figure>
      )
    }
    const markdown = block.content_zh_md || block.content_md || block.content || ''
    if (!markdown.trim()) return null
    return (
      <article className={`document-block ${block.block_type}`} key={block.id}>
        <ReactMarkdown>{markdown}</ReactMarkdown>
      </article>
    )
  }

  function renderStructuredDocument() {
    if (!structured?.blocks.length) {
      return <p className="empty-copy">暂无结构化内容，点击“重建结构”解析 PDF 页面、文字块和图片。</p>
    }
    return (
      <div className="structured-document">
        <div className={`structure-diagnostic ${structured.diagnostics.is_image_pdf ? 'warning' : ''}`}>
          <strong>{structured.diagnostics.is_image_pdf ? '图片版 PDF' : '文本 PDF'}</strong>
          <span>
            {structured.diagnostics.pages} 页 · {structured.diagnostics.text_blocks} 个文本块 · {structured.diagnostics.image_blocks} 个图片块
            {structured.diagnostics.scanned_pages ? ` · ${structured.diagnostics.scanned_pages} 页需 OCR` : ''}
          </span>
        </div>
        {structured.blocks.map(renderBlock)}
      </div>
    )
  }

  function renderAssetContext() {
    const assets = structured?.blocks.filter((block) => ['figure', 'page_image'].includes(block.block_type) && block.asset_url) || []
    if (!assets.length) return null
    return (
      <section className="translation-assets">
        <h2>原文图表与图片上下文</h2>
        <p>这些图片来自 PDF 页面，可作为后续 OCR、图表解析和选区问答的上下文。</p>
        {assets.map(renderBlock)}
      </section>
    )
  }

  return (
    <div className="terminal-shell">
      <header className="topbar">
        <div className="brand">
          <FileText size={22} />
          <div>
            <strong>Financial Workbench</strong>
            <span>研报知识操作台</span>
          </div>
        </div>
        <div className="global-search">
          <Search size={16} />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => event.key === 'Enter' && loadReports(event.currentTarget.value)}
            placeholder="搜索标题、股票、主题，例如 broker:GS AI data center"
          />
        </div>
        <div className="top-actions">
          <button className="icon-button" onClick={() => setSettingsOpen(true)} title="Settings">
            <Settings size={18} />
          </button>
          <button onClick={() => setToolsOpen(true)} title="导入和同步">
            <FolderInput size={17} />
            导入/同步
          </button>
          <button className="icon-button" onClick={() => loadReports()} title="刷新研报">
            <RefreshCw size={18} />
          </button>
        </div>
      </header>

      <main className="workbench-grid">
        <aside className="left-rail report-rail">
          <section className="library-header">
            <div>
              <span>研报库</span>
              <strong>{reports.length}</strong>
            </div>
            <div className="library-actions">
              <button type="button" onClick={translateMissingTitles} disabled={busy === 'titles'}>
                <Sparkles size={14} />
                补中文标题
              </button>
              <button type="button" onClick={() => setToolsOpen(true)}>
                <FileDown size={14} />
                获取研报
              </button>
            </div>
          </section>

          <section className="filter-strip library-filter">
            <select value={broker} onChange={(event) => setBroker(event.target.value)}>
              <option value="">全部券商</option>
              {brokers.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
            <button onClick={() => loadReports()}>
              <Search size={14} />
            </button>
          </section>
          {(titleStatus || titleError) && (
            <div className={`library-status ${titleError ? 'error' : ''}`}>{titleError || titleStatus}</div>
          )}

          <div className="report-list">
            {reports.map((report) => (
              <button
                key={report.id}
                className={`report-row ${selectedReport?.id === report.id ? 'active' : ''}`}
                onClick={() => setSelectedReport(report)}
              >
                <span className={`report-title ${report.title_zh ? '' : 'pending-title'}`}>
                  {report.title_zh || report.title_original || report.filename}
                </span>
                <span className="report-subtitle">
                  {report.title_zh ? (report.title_original || report.filename) : '待翻译标题，点击“补中文标题”生成'}
                </span>
                <span className="report-meta">
                  <b>{report.broker || 'Unknown'}</b>
                  <i>{report.report_date || 'No date'}</i>
                  {!report.title_zh && <em>待翻译</em>}
                  {report.bookmarked && <Bookmark size={13} />}
                </span>
                {report.summary && <span className="report-summary">{report.summary}</span>}
              </button>
            ))}
          </div>
        </aside>

        <section className="reader-pane">
          <div className="reader-header">
            <div>
              <h1>{reportTitle(selectedReport || undefined)}</h1>
              <p>{selectedReport?.title_original || selectedReport?.filename || '导入或选择一份 PDF 研报开始'}</p>
            </div>
            <div className="toolbar">
              <button onClick={rebuildStructure} disabled={!selectedReport || busy === 'structure'}><RefreshCw size={15} />重建结构</button>
              <button onClick={visionTranslateSelected} disabled={!selectedReport || busy === 'vision-translate'}><Sparkles size={15} />视觉识别</button>
              <button onClick={translateSelected} disabled={!selectedReport || busy === 'translate'}><Sparkles size={15} />翻译</button>
              <button onClick={summarizeSelected} disabled={!selectedReport || busy === 'summary'}><MessageSquareText size={15} />摘要</button>
              <button onClick={() => selectedReport && reportApi.bookmark(selectedReport.id).then(() => loadReports())} disabled={!selectedReport}><Bookmark size={15} />标记</button>
            </div>
          </div>

          <div className="tabbar">
            {(['pdf', 'text', 'translation', 'summary'] as CenterTab[]).map((tab) => (
              <button key={tab} className={centerTab === tab ? 'selected' : ''} onClick={() => setCenterTab(tab)}>
                {tab === 'pdf' ? 'PDF' : tab === 'text' ? '文本' : tab === 'translation' ? '翻译' : '摘要'}
              </button>
            ))}
          </div>

          <div className="reader-body">
            {centerTab === 'pdf' && selectedReport && <iframe title="PDF" src={reportApi.getPDF(selectedReport.id)} />}
            {centerTab === 'text' && (
              <div className="markdown-document">
                {(readerError || readerStatus) && (
                  <div className={`reader-banner ${readerError ? 'error' : ''}`}>{readerError || readerStatus}</div>
                )}
                {renderStructuredDocument()}
              </div>
            )}
            {centerTab === 'translation' && (
              <div className="markdown-document translation-document">
                {(readerError || readerStatus) && (
                  <div className={`reader-banner ${readerError ? 'error' : ''}`}>{readerError || readerStatus}</div>
                )}
                {content?.translated_text ? (
                  <ReactMarkdown>{content.translated_text}</ReactMarkdown>
                ) : structured?.diagnostics.is_image_pdf ? (
                  <>{renderStructuredDocument()}</>
                ) : (
                  <p className="empty-copy">点击右上角“翻译”生成中文全文</p>
                )}
                {renderAssetContext()}
              </div>
            )}
            {centerTab === 'summary' && (
              <div className="summary-panel">
                <h2>{readerError || readerStatus || content?.summary || '暂无摘要'}</h2>
                <pre>{content?.key_points ? JSON.stringify(content.key_points, null, 2) : '点击“摘要”生成结构化摘要'}</pre>
              </div>
            )}
          </div>
        </section>

        <aside className="right-rail">
          <div className="right-tabs">
            <button className={rightTab === 'ai' ? 'selected' : ''} onClick={() => setRightTab('ai')}><Bot size={15} />AI</button>
            <button className={rightTab === 'notes' ? 'selected' : ''} onClick={() => setRightTab('notes')}><NotebookPen size={15} />笔记</button>
            <button className={rightTab === 'jobs' ? 'selected' : ''} onClick={() => setRightTab('jobs')}><FileDown size={15} />任务</button>
            <button className={rightTab === 'related' ? 'selected' : ''} onClick={() => setRightTab('related')}><Tags size={15} />相关</button>
          </div>

          {rightTab === 'ai' && (
            <section className="ai-panel">
              <div className="quick-actions">
                {['总结这份报告的核心观点', '主要风险有哪些？', '提取评级和目标价', '找出相反观点'].map((item) => (
                  <button key={item} onClick={() => sendMessage(item)}>{item}</button>
                ))}
              </div>
              <div className="messages">
                {messages.map((message) => (
                  <div key={message.id} className={`message ${message.role}`}>
                    <ReactMarkdown>{message.content}</ReactMarkdown>
                  </div>
                ))}
                {busy === 'chat' && <div className="message assistant muted">AI 正在分析研报...</div>}
              </div>
              <div className="chat-input">
                <input value={chatInput} onChange={(event) => setChatInput(event.target.value)} onKeyDown={(event) => event.key === 'Enter' && sendMessage()} placeholder="问当前研报或全库问题" />
                <button onClick={() => sendMessage()}><Send size={16} /></button>
              </div>
            </section>
          )}

          {rightTab === 'notes' && (
            <section className="notes-panel">
              <div className="note-list">
                {notes.map((note) => (
                  <button key={note.id} className={activeNote?.id === note.id ? 'active' : ''} onClick={() => setActiveNote(note)}>
                    {note.title}
                  </button>
                ))}
              </div>
              <input className="note-title" value={activeNote?.title || ''} onChange={(event) => setActiveNote((note) => note ? { ...note, title: event.target.value } : note)} placeholder="笔记标题" />
              <textarea value={activeNote?.content_md || ''} onChange={(event) => setActiveNote((note) => note ? { ...note, content_md: event.target.value } : note)} placeholder="写下投资假设、跟踪事项、反方观点..." />
              <div className="note-actions">
                <button onClick={createOrUpdateNote}>保存笔记</button>
                <button onClick={linkCurrentReport} disabled={!activeNote || !selectedReport}>关联当前研报</button>
              </div>
            </section>
          )}

          {rightTab === 'jobs' && (
            <section className="jobs-panel">
              <div className="jobs-header">
                <div>
                  <h3>下载任务</h3>
                  <p>飞书下载、导入和解析进度会显示在这里。</p>
                </div>
                <button type="button" onClick={loadJobs}>
                  <RefreshCw size={14} />
                  刷新
                </button>
              </div>
              <div className="job-list">
                {jobsError && <div className="job-error-banner">{jobsError}</div>}
                {jobs.map((job) => (
                  <article key={job.id} className={`job-card ${activeJobId === job.id ? 'active' : ''}`}>
                    <div className="job-card-head">
                      <strong>{jobLabel(job.type)}</strong>
                      <b className={`job-status ${job.status}`}>{jobStatusText(job)}</b>
                    </div>
                    <div className="job-progress">
                      <span style={{ width: `${jobProgress(job)}%` }} />
                    </div>
                    <div className="job-counts">
                      <span>{job.processed || 0}/{job.total || 0}</span>
                      <span>失败 {job.failed || 0}</span>
                      <span>{jobProgress(job)}%</span>
                    </div>
                    {job.current_item && <p className="job-current">{job.current_item}</p>}
                    {job.error && <p className="job-error">{job.error}</p>}
                  </article>
                ))}
                {!jobs.length && <div className="job-empty">暂无任务</div>}
              </div>
            </section>
          )}

          {rightTab === 'related' && (
            <section className="related-panel">
              <h3>相关片段</h3>
              {searchHits.map((hit) => (
                <article key={`${hit.report_id}-${hit.content.slice(0, 12)}`}>
                  <strong>{hit.report_title}</strong>
                  <p>{hit.content}</p>
                </article>
              ))}
              <h3>任务中心</h3>
              {jobs.slice(0, 6).map((job) => (
                <div className="job-row" key={job.id}>
                  <span>{job.type}</span>
                  <b>{job.status}</b>
                  <small>{job.processed || 0}/{job.total || 0}</small>
                </div>
              ))}
            </section>
          )}
        </aside>
      </main>

      {feishuBrowserOpen && (
        <div className="modal-backdrop" role="presentation">
          <section className="feishu-modal" role="dialog" aria-modal="true" aria-label="飞书云盘内容">
            <header className="feishu-modal-header">
              <div>
                <h2>飞书云盘内容</h2>
                <p>{feishuFolders.find((folder) => folder.folder_token === selectedFolderToken)?.name || currentFeishuFolderName}</p>
              </div>
              <button className="modal-close" type="button" onClick={() => setFeishuBrowserOpen(false)} title="关闭">
                <X size={18} />
              </button>
            </header>

            <div className="feishu-modal-toolbar">
              <button type="button" onClick={backFeishuFolder} disabled={!feishuFolderStack.length || busy === 'feishu-preview'} title="返回上级">
                <ChevronLeft size={16} />
                返回上级
              </button>
              <div className="feishu-path">
                {feishuFolderStack.map((folder) => folder.name).concat(currentFeishuFolderName || '请选择云盘目录').join(' / ')}
              </div>
              <button type="button" onClick={() => previewFeishuFolder()} disabled={busy === 'feishu-preview'}>
                <RefreshCw size={15} />
                刷新
              </button>
            </div>

            {(feishuStatus || feishuError) && (
              <div className={`feishu-status modal-status ${feishuError ? 'error' : ''}`}>{feishuError || feishuStatus}</div>
            )}

            <div className="feishu-modal-list">
              {feishuFiles.map((file) => (
                file.type === 'folder' ? (
                  <button key={file.source_file_id} type="button" className="feishu-modal-row folder" onClick={() => openFeishuFolder(file)} disabled={busy === 'feishu-preview'}>
                    <FolderOpen size={18} />
                    <span>
                      <b>{file.name}</b>
                      <small>文件夹，点击进入</small>
                    </span>
                  </button>
                ) : (
                  <label key={file.source_file_id} className="feishu-modal-row">
                    <input
                      type="checkbox"
                      disabled={!file.downloadable}
                      checked={selectedFeishuIds.has(file.source_file_id)}
                      onChange={(event) => {
                        setSelectedFeishuIds((current) => {
                          const next = new Set(current)
                          if (event.target.checked) next.add(file.source_file_id)
                          else next.delete(file.source_file_id)
                          return next
                        })
                        setSelectedFeishuFiles((current) => {
                          const next = { ...current }
                          if (event.target.checked) next[file.source_file_id] = file
                          else delete next[file.source_file_id]
                          return next
                        })
                      }}
                    />
                    <span>
                      <b>{file.name}</b>
                      <small>{file.downloadable ? 'PDF，可下载' : `${file.type}，暂不支持下载`}</small>
                    </span>
                  </label>
                )
              ))}
              {!feishuFiles.length && busy !== 'feishu-preview' && (
                <div className="feishu-empty">当前目录暂无可展示内容</div>
              )}
            </div>

            <footer className="feishu-modal-footer">
              <span>已选 {selectedFeishuIds.size} 个 PDF</span>
              <div>
                <button type="button" onClick={() => {
                  setSelectedFeishuIds(new Set())
                  setSelectedFeishuFiles({})
                }} disabled={!selectedFeishuIds.size}>
                  清空选择
                </button>
                <button className="command-button amber" type="button" onClick={downloadSelectedFeishu} disabled={!selectedFeishuIds.size || busy === 'feishu-download'}>
                  <FileDown size={15} />
                  下载选中
                </button>
              </div>
            </footer>
          </section>
        </div>
      )}

      {settingsOpen && (
        <div className="modal-backdrop" role="presentation">
          <section className="settings-modal" role="dialog" aria-modal="true" aria-label="Settings">
            <header className="tools-modal-header">
              <div>
                <span>Settings</span>
                <h2>界面设置</h2>
                <p>选择工作台的配色主题，设置会保存在本机浏览器。</p>
              </div>
              <button className="modal-close" type="button" onClick={() => setSettingsOpen(false)} title="关闭">
                <X size={18} />
              </button>
            </header>

            <div className="settings-body">
              <section className="setting-card">
                <div className="setting-copy">
                  <strong>主题配色</strong>
                  <span>默认使用上次的 Apple 蓝灰风格，也可以切换回金融深绿配色。</span>
                </div>
                <div className="theme-options" role="radiogroup" aria-label="Theme">
                  <button
                    type="button"
                    className={theme === 'apple' ? 'selected' : ''}
                    onClick={() => setTheme('apple')}
                    role="radio"
                    aria-checked={theme === 'apple'}
                  >
                    <span className="theme-swatch apple-swatch" />
                    <span>
                      <b>Apple 蓝灰</b>
                      <small>默认</small>
                    </span>
                  </button>
                  <button
                    type="button"
                    className={theme === 'finance' ? 'selected' : ''}
                    onClick={() => setTheme('finance')}
                    role="radio"
                    aria-checked={theme === 'finance'}
                  >
                    <span className="theme-swatch finance-swatch" />
                    <span>
                      <b>金融深绿</b>
                      <small>当前金融风</small>
                    </span>
                  </button>
                </div>
              </section>
            </div>
          </section>
        </div>
      )}

      {toolsOpen && (
        <div className="modal-backdrop" role="presentation">
          <section className="tools-modal" role="dialog" aria-modal="true" aria-label="导入和同步">
            <header className="tools-modal-header">
              <div>
                <span>Report Intake</span>
                <h2>导入研报</h2>
                <p>从本地目录批量入库，或进入飞书云盘选择需要下载的 PDF。</p>
              </div>
              <button className="modal-close" type="button" onClick={() => setToolsOpen(false)} title="关闭">
                <X size={18} />
              </button>
            </header>

            <div className="tools-grid">
              <section className="tool-panel local-tool-panel">
                <div className="tool-panel-head">
                  <div className="tool-icon">
                    <FolderInput size={19} />
                  </div>
                  <div>
                    <strong>本地文件夹</strong>
                    <span>批量导入已有 PDF</span>
                  </div>
                </div>
                <label className="field-label">
                  <span>目录路径</span>
                  <input className="line-input" value={folderPath} onChange={(event) => setFolderPath(event.target.value)} />
                </label>
                <div className="tool-panel-footer">
                  <small>导入后可在右侧“任务”查看解析进度</small>
                  <button className="command-button" onClick={ingestFolder} disabled={busy === 'ingest'}>
                    <FileDown size={15} />
                    导入文件夹
                  </button>
                </div>
              </section>

              <section className="tool-panel feishu-band">
                <div className="tool-panel-head">
                  <div className="tool-icon amber-icon">
                    <FileDown size={19} />
                  </div>
                  <div>
                    <strong>飞书云盘</strong>
                    <span>先浏览目录，再勾选下载</span>
                  </div>
                </div>
                <label className="field-label">
                  <span>云盘目录</span>
                  <select
                    className="line-input"
                    value={selectedFolderToken}
                    onChange={(event) => {
                      const folder = feishuFolders.find((item) => item.folder_token === event.target.value)
                      setSelectedFolderToken(event.target.value)
                      setCurrentFeishuFolderName(folder?.name || '')
                      setFeishuFolderStack([])
                      setFeishuFiles([])
                      setSelectedFeishuIds(new Set())
                      setSelectedFeishuFiles({})
                      setFeishuStatus('')
                      setFeishuError('')
                    }}
                  >
                    {feishuFolders.map((folder) => (
                      <option key={folder.folder_token} value={folder.folder_token}>{folder.name}</option>
                    ))}
                  </select>
                </label>
                <div className="tool-option-row">
                  <label className="check-row">
                    <input type="checkbox" checked={recursivePreview} onChange={(event) => setRecursivePreview(event.target.checked)} />
                    递归预览两层
                  </label>
                  <span>{feishuAuthorized ? '已授权' : '按需授权'}</span>
                </div>
                {(feishuStatus || feishuError) && (
                  <div className={`feishu-status ${feishuError ? 'error' : ''}`}>{feishuError || feishuStatus}</div>
                )}
                <div className="tool-panel-footer">
                  <small>已选 {selectedFeishuIds.size} 个 PDF</small>
                  <button className="command-button amber" onClick={openFeishuBrowser} disabled={busy === 'feishu-preview'}>
                    <Search size={15} />
                    查看云盘内容
                  </button>
                </div>
              </section>
            </div>
          </section>
        </div>
      )}
    </div>
  )
}

export default App
