# 金融研报工作台产品与技术文档

## 1. 产品定位

金融研报工作台是一个面向个人或小团队投研场景的本地优先系统，用于自动同步、沉淀、检索、阅读、翻译、总结和对话分析海外/国内券商研报。

核心目标不是做一个普通 PDF 管理器，而是做一个“研报知识操作台”：

- 自动从飞书云盘等来源拉取 PDF 研报，完成去重、归档、解析和入库。
- 左侧管理全部研报，标题自动翻译为中文，支持按券商、行业、股票、日期、标签筛选。
- 中间阅读 PDF、抽取文本、中文翻译、摘要、关键图表说明。
- 右侧 AI 对话框可以针对当前研报或全部研报进行总结、比较、检索和投资分析。
- 支持用户标记研报、写笔记、建立笔记与多份研报的链接。
- LLM 调用能力抽成独立 Python 包，供本项目和其他项目复用。

## 2. 用户场景

### 2.1 每日同步

用户把研报放在飞书云盘指定目录。系统定时扫描飞书目录，发现新 PDF 后下载到本地对象存储/文件目录，计算 hash 去重，解析元数据、全文、页数、券商、日期、股票代码、标题，并生成摘要、标题中文翻译和向量索引。

### 2.2 快速阅读

用户在左侧研报列表中看到新导入研报，标题以“中文标题 + 英文原题”展示。点击后进入阅读区，可以查看原始 PDF、提取文本、中文翻译、AI 摘要和关键结论。

### 2.3 AI 分析

用户在右侧对话框提问：

- “总结今天所有 AI 相关研报的共识和分歧。”
- “比较高盛和摩根士丹利对中国互联网的观点。”
- “这份报告的核心假设、目标价和风险是什么？”
- “找出过去一个月提到 TSMC capex 的报告。”

系统会根据当前上下文选择工具：全文检索、向量检索、读取研报、聚合摘要、跨研报比较、引用来源。

### 2.4 投研笔记

用户可以收藏/标记研报，写笔记，给笔记绑定一份或多份研报。后续可以从研报跳到笔记，也可以从笔记回看相关研报。

## 3. MVP 范围

### 3.1 第一版必须有

- 本地文件夹导入 PDF。
- 飞书云盘指定目录同步 PDF。
- PDF 存储、去重、解析全文。
- 研报列表、筛选、搜索、详情阅读。
- 标题翻译、全文翻译、摘要生成。
- 当前研报 AI 对话。
- 全库检索问答：关键词检索 + 向量检索。
- 收藏、标签、笔记、笔记关联研报。
- 后台任务进度可见。

### 3.2 第二版增强

- 图表/图片理解：对 PDF 页面截图中的图表进行视觉模型解析。
- 多研报主题聚合：自动生成“每日 AI 半导体更新”等专题。
- 时间线和观点演变：同一股票/行业不同日期观点变化。
- 飞书消息或群机器人推送每日 digest。
- 权限、多用户、团队协作。

## 4. 技术选型

### 4.1 后端

- Python 3.11+
- FastAPI：HTTP API 与 SSE 流式输出。
- SQLAlchemy 2.x + Alembic：ORM 与迁移。
- PostgreSQL 15+：主数据库。
- pgvector：向量检索。
- Redis + Celery/RQ：异步任务、定时同步、PDF 解析、AI 批处理。
- PyMuPDF：PDF 文本提取、页面截图。
- lark-oapi/httpx：飞书云盘 API。
- OpenAI Python SDK：兼容 AIHUB 网关。

### 4.2 前端

推荐：React + TypeScript + Vite。

理由：`OverseasAnalystReport` 已经使用 React/Vite/FastAPI 组合，迁移成本低，组件和 hooks 可复用。UI 建议在现有基础上升级，而不是重写成完全陌生技术栈。

依赖建议：

- `@tanstack/react-query`：服务端状态。
- `react-router-dom`：页面路由。
- `react-pdf` 或 PDF.js：PDF 阅读。
- `lucide-react`：操作图标。
- `zustand`：轻量 UI 状态。
- `tailwindcss`：快速实现高密度投研界面。
- `react-markdown`：AI 输出和笔记渲染。

## 5. 与 OverseasAnalystReport 的复用关系

已有项目可复用：

- PDF 解析：`backend/app/services/pdf_processor.py`
- 批量导入：`backend/app/api/routes/batch.py`、`backend/app/tasks/batch_processing.py`
- 翻译服务：`backend/app/services/translator.py`
- 当前研报聊天：`backend/app/services/chat_service.py`
- 研报模型基础：`backend/app/models/report.py`
- 前端 PDF 阅读、列表、聊天面板雏形。

需要重构/升级：

- LLM 调用不要散落在 `translator.py`、`chat_service.py` 中，应抽成独立库。
- embedding 当前以 text 字符串存储，需要改成 pgvector。
- 搜索需要同时支持 PostgreSQL full-text、metadata filter、vector search。
- 旧项目主要是本地文件夹导入，飞书云盘同步需要新增 connector。
- 旧聊天主要绑定单研报，新工作台需要支持当前研报、选中多研报、全库 RAG。
- 需要新增 notes/bookmarks/tags/relation 数据模型。

## 6. 系统架构

```mermaid
flowchart LR
    Feishu["飞书云盘"] --> Sync["同步任务"]
    Local["本地文件夹"] --> Ingest["导入任务"]
    Sync --> Store["PDF 文件存储"]
    Ingest --> Store
    Store --> Parser["PDF 解析"]
    Parser --> DB["PostgreSQL"]
    Parser --> Vector["pgvector"]
    DB --> API["FastAPI"]
    Vector --> API
    API --> Web["React 工作台"]
    API --> Worker["Celery Worker"]
    Worker --> LLM["financial-llm-kit"]
    API --> LLM
```

## 7. 推荐代码结构

```text
financial_workbench/
  backend/
    app/
      api/
        routes/
          reports.py
          search.py
          chat.py
          notes.py
          tags.py
          sync_sources.py
          jobs.py
      core/
        config.py
        database.py
        storage.py
      connectors/
        feishu_drive.py
        local_folder.py
      models/
        report.py
        note.py
        tag.py
        job.py
        sync_source.py
        chat.py
      schemas/
      services/
        ingestion_service.py
        pdf_service.py
        report_ai_service.py
        retrieval_service.py
        note_service.py
      tasks/
        ingest_tasks.py
        sync_tasks.py
        ai_tasks.py
      tests/
  packages/
    financial_llm_kit/
      financial_llm_kit/
        client.py
        schemas.py
        prompts.py
        text.py
        vision.py
        embeddings.py
        retry.py
      pyproject.toml
      README.md
  frontend/
    src/
      app/
      components/
      features/
        reports/
        reader/
        chat/
        notes/
        search/
        sync/
      services/
      types/
```

## 8. 数据库设计

### 8.1 reports

研报主表。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | uuid | 主键 |
| source_id | uuid/null | 来源 |
| source_file_id | text/null | 飞书 file_token 或本地路径标识 |
| filename | text | 原始文件名 |
| title_original | text | 原始标题 |
| title_zh | text | 中文标题 |
| broker | text | 券商 |
| report_date | date | 研报日期 |
| page_count | int | 页数 |
| file_hash | text | sha256 去重 |
| file_path | text | 本地 PDF 路径 |
| file_size | bigint | 文件大小 |
| language | text | 语言 |
| status | text | pending/parsed/indexed/failed |
| created_at | timestamptz | 创建时间 |
| updated_at | timestamptz | 更新时间 |

### 8.2 report_contents

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | uuid | 主键 |
| report_id | uuid | 外键 |
| full_text | text | 全文 |
| translated_text | text | 全文中文翻译 |
| summary | text | 摘要 |
| key_points | jsonb | 核心观点、评级、目标价、风险 |
| extraction_meta | jsonb | 解析元数据 |

### 8.3 report_chunks

用于 RAG 检索。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | uuid | 主键 |
| report_id | uuid | 外键 |
| chunk_index | int | 分块序号 |
| page_start | int/null | 起始页 |
| page_end | int/null | 结束页 |
| content | text | 原文分块 |
| content_zh | text/null | 中文分块 |
| embedding | vector | 向量 |
| token_count | int | token 数 |

### 8.4 tags / report_tags

标签支持系统标签和用户标签。

```sql
tags(id, name, color, type, created_at)
report_tags(report_id, tag_id, created_at)
```

### 8.5 notes / note_report_links

```sql
notes(
  id uuid primary key,
  title text,
  content_md text,
  status text,
  created_at timestamptz,
  updated_at timestamptz
);

note_report_links(
  note_id uuid,
  report_id uuid,
  quote_text text null,
  page_number int null,
  created_at timestamptz
);
```

### 8.6 bookmarks

```sql
bookmarks(
  id uuid primary key,
  report_id uuid,
  mark_type text, -- favorite/read_later/important
  note text null,
  created_at timestamptz
);
```

### 8.7 sync_sources / sync_files

```sql
sync_sources(
  id uuid primary key,
  type text, -- feishu/local
  name text,
  config jsonb,
  enabled bool,
  last_synced_at timestamptz null
);

sync_files(
  id uuid primary key,
  source_id uuid,
  source_file_id text,
  name text,
  path text,
  file_hash text null,
  status text,
  report_id uuid null,
  error text null,
  updated_at timestamptz
);
```

## 9. 飞书云盘同步设计

### 9.1 配置

`.env`：

```env
FEISHU_APP_ID=
FEISHU_APP_SECRET=
FEISHU_ROOT_FOLDER_TOKEN=
FEISHU_SYNC_INTERVAL_MINUTES=30
REPORT_STORAGE_DIR=E:/financial_workbench_data/reports
```

### 9.2 同步流程

```mermaid
sequenceDiagram
    participant W as Worker
    participant F as Feishu Drive
    participant DB as Database
    participant S as Storage

    W->>F: 获取 tenant_access_token
    W->>F: 递归列出文件夹
    W->>DB: upsert sync_files
    W->>F: 下载新增/变更 PDF
    W->>S: 保存 PDF
    W->>DB: 创建 ingest job
    W->>W: 解析 PDF + AI 处理 + 索引
```

### 9.3 Connector 接口

```python
from typing import Protocol, Iterable
from dataclasses import dataclass

@dataclass
class RemoteFile:
    source_file_id: str
    name: str
    path: str
    size: int | None
    modified_at: str | None

class FileSourceConnector(Protocol):
    def list_files(self) -> Iterable[RemoteFile]: ...
    def download_file(self, source_file_id: str, target_path: str) -> None: ...
```

`FeishuDriveConnector` 和 `LocalFolderConnector` 都实现这套接口，导入流水线无需关心文件来自哪里。

## 10. PDF 与 AI 处理流水线

### 10.1 导入步骤

1. 发现文件。
2. 保存到规范目录：`{storage}/{yyyy}/{broker}/{sha256}.pdf`。
3. 计算 sha256 去重。
4. PyMuPDF 抽取全文和页数。
5. 从文件名/路径/文本识别标题、券商、日期、股票代码。
6. LLM 翻译标题。
7. LLM 生成结构化摘要。
8. 文本分块。
9. 生成 embedding 写入 `report_chunks.embedding`。
10. 状态更新为 indexed。

### 10.2 结构化摘要 schema

```json
{
  "one_sentence": "一句话总结",
  "investment_thesis": ["核心论点"],
  "rating": "Buy/Neutral/Sell/unknown",
  "target_price": "目标价或 unknown",
  "key_data": ["关键数据"],
  "risks": ["风险"],
  "companies": ["公司/股票"],
  "industries": ["行业"],
  "region": "地区"
}
```

## 11. 独立 LLM 库设计

包名建议：`financial-llm-kit`。

### 11.1 设计目标

- 封装 AIHUB/OpenAI-compatible 调用。
- 支持 Chat Completions 和 Responses API。
- 支持文本、图片、多轮对话、流式输出、结构化 JSON 输出、embedding。
- 内置金融研报常用 prompt。
- 支持重试、超时、日志、token 预算、模型配置。
- 不依赖 FastAPI，可被其他项目 import。

### 11.2 使用示例

```python
from financial_llm_kit import LLMClient, ReportPrompts

client = LLMClient(
    api_key="...",
    base_url="https://aihub.gz4399.com/v1",
    model="gpt-5.2",
)

title_zh = client.text(
    instructions=ReportPrompts.title_translator(),
    input="Goldman Sachs - China Internet: Pivotal year for AI investments"
)

summary = client.json(
    instructions=ReportPrompts.report_summary_schema(),
    input=report_text[:30000],
)
```

### 11.3 库内模块

```text
financial_llm_kit/
  client.py       # 统一 client
  schemas.py      # Pydantic 输出结构
  prompts.py      # 金融 prompt
  text.py         # chunk、清洗、token 估算
  embeddings.py   # embedding 封装
  vision.py       # 图片 base64 与视觉模型
  retry.py        # retry/backoff
```

### 11.4 适配当前接口文档

AIHUB 网关兼容 OpenAI SDK：

```python
from openai import OpenAI

client = OpenAI(
    api_key=settings.AIHUB_API_KEY,
    base_url="https://aihub.gz4399.com/v1",
)

response = client.responses.create(
    model=settings.AIHUB_MODEL,
    instructions="你是专业金融分析师。",
    input="总结这份研报。",
)
```

图片理解支持本地图片 base64：

```python
response = client.responses.create(
    model=settings.AIHUB_VISION_MODEL,
    input=[{
        "role": "user",
        "content": [
            {"type": "input_image", "image_url": image_url},
            {"type": "input_text", "text": "解析这张研报图表。"}
        ],
    }]
)
```

注意：当前 `图片理解.txt` 示例里 `image_url = f"data:image/png;base64,{image_data}"` 使用了未定义变量，应改为 `image`。

## 12. 检索与 RAG 设计

### 12.1 检索入口

统一接口：

```http
POST /api/search
```

请求：

```json
{
  "query": "TSMC capex AI server",
  "mode": "hybrid",
  "filters": {
    "broker": ["Goldman Sachs", "Morgan Stanley"],
    "date_from": "2026-01-01",
    "date_to": "2026-06-30",
    "tags": ["AI", "半导体"]
  },
  "limit": 20
}
```

### 12.2 混合检索

- metadata filter：日期、券商、股票、标签。
- full-text search：标题、全文、摘要。
- vector search：`report_chunks.embedding`。
- rerank：优先标题命中、近期报告、用户收藏、chunk 相关度。

### 12.3 对话引用

AI 回答必须带来源引用：

```text
结论：高盛更强调 AI capex 持续性，摩根士丹利更关注估值消化。

来源：
[1] Goldman Sachs - China & ASEAN Data Centers, p.3
[2] Morgan Stanley - AI Adoption and Future of Work, p.12
```

## 13. API 设计

### 13.1 Reports

```http
GET    /api/reports
GET    /api/reports/{id}
GET    /api/reports/{id}/pdf
GET    /api/reports/{id}/content
POST   /api/reports/{id}/translate-title
POST   /api/reports/{id}/translate
POST   /api/reports/{id}/summarize
POST   /api/reports/{id}/bookmark
DELETE /api/reports/{id}/bookmark
```

### 13.2 Search

```http
POST /api/search
POST /api/search/ask
```

### 13.3 Chat

```http
POST /api/chat/sessions
GET  /api/chat/sessions/{id}/messages
POST /api/chat/sessions/{id}/messages
GET  /api/chat/sessions/{id}/stream
```

`context_scope`：

```json
{
  "scope": "current_report | selected_reports | all_reports",
  "report_ids": ["..."]
}
```

### 13.4 Notes

```http
GET    /api/notes
POST   /api/notes
GET    /api/notes/{id}
PATCH  /api/notes/{id}
DELETE /api/notes/{id}
POST   /api/notes/{id}/link-report
DELETE /api/notes/{id}/link-report/{report_id}
```

### 13.5 Sync

```http
GET  /api/sync-sources
POST /api/sync-sources
POST /api/sync-sources/{id}/run
GET  /api/jobs/{id}
```

## 14. 前端界面设计

### 14.1 整体方向

界面应像 Bloomberg/券商投研终端的轻量版：高信息密度、低装饰、强可扫描性。不要做营销页，也不要做大卡片堆叠。首屏就是可用工作台。

视觉建议：

- 主背景：接近白色的冷灰。
- 主文字：高对比墨黑。
- 强调色：金融终端感的青绿色/琥珀色少量使用。
- 券商、行业、标签使用小色块。
- 卡片圆角不超过 8px。
- 所有工具按钮优先使用 lucide 图标。

### 14.2 主工作台三栏布局

```text
┌──────────────────────────────────────────────────────────────┐
│ 顶栏：全局搜索 / 同步状态 / 设置 / 快捷命令                    │
├───────────────┬──────────────────────────────┬───────────────┤
│ 左栏 300px     │ 中间阅读区                    │ 右栏 420px     │
│ 研报列表       │ PDF / 文本 / 翻译 / 摘要 Tab   │ AI 对话 / 笔记 │
│ 筛选器         │ 页码、缩放、引用选区           │                │
└───────────────┴──────────────────────────────┴───────────────┘
```

### 14.3 顶栏

包含：

- 全局搜索输入框。
- 同步按钮与最近同步时间。
- 后台任务状态入口。
- 设置按钮。

搜索框支持命令式输入：

- `broker:GS AI data center`
- `tag:重点 TSMC`
- `date:2026-01..2026-06`

### 14.4 左侧研报列表

列表项展示：

- 中文标题。
- 英文原题折叠为次级信息。
- 券商、日期、页数、股票代码。
- 摘要第一句。
- 收藏/重要标记图标。
- 同步/解析状态。

列表顶部筛选：

- 日期范围。
- 券商。
- 行业。
- 股票代码。
- 标签。
- 是否已读/收藏/有笔记。

### 14.5 中间阅读区

Tab：

- PDF：原始研报。
- 文本：抽取的英文全文。
- 翻译：中文翻译，支持生成进度。
- 摘要：结构化摘要、核心观点、风险、目标价。

PDF 工具栏：

- 上一页/下一页。
- 缩放。
- 搜索页内文本。
- 截图解析图表。
- 对选中文本提问。
- 将选中文本加入笔记。

### 14.6 右侧 AI 与笔记区

右栏用 Tabs：

- AI
- 笔记
- 相关研报

AI 面板：

- 上方有上下文选择：当前研报 / 选中研报 / 全库。
- 快捷按钮：总结、提取风险、比较观点、找反方观点、生成笔记。
- 回答带引用，可点击定位到研报或页面。

笔记面板：

- Markdown 编辑。
- 关联当前研报。
- 插入选中文本引用。
- 添加标签。

## 15. 关键代码实现建议

### 15.1 LLM client 封装

```python
class LLMClient:
    def __init__(self, api_key: str, base_url: str, model: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def text(self, input: str, instructions: str | None = None) -> str:
        response = self.client.responses.create(
            model=self.model,
            instructions=instructions,
            input=input,
        )
        return response.output_text

    def stream(self, input: str, instructions: str | None = None):
        return self.client.responses.create(
            model=self.model,
            instructions=instructions,
            input=input,
            stream=True,
        )
```

### 15.2 RAG 服务

```python
class RetrievalService:
    def search(self, query: str, filters: dict, limit: int = 10):
        keyword_hits = self.keyword_search(query, filters, limit)
        vector_hits = self.vector_search(query, filters, limit)
        return self.merge_and_rerank(keyword_hits, vector_hits)

    def build_context(self, hits):
        return "\n\n".join(
            f"[{i+1}] {hit.report_title} p.{hit.page_start}\n{hit.content}"
            for i, hit in enumerate(hits)
        )
```

### 15.3 对话工具编排

初版不用上复杂 agent 框架，先实现可控 tool routing：

```python
class ReportAIService:
    def answer(self, question: str, scope: ChatScope):
        if scope.scope == "current_report":
            context = self.retrieval.search_in_reports(question, scope.report_ids)
        elif scope.scope == "selected_reports":
            context = self.retrieval.search_in_reports(question, scope.report_ids)
        else:
            context = self.retrieval.search(question, filters={})

        return self.llm.text(
            instructions=ReportPrompts.qa_with_citations(),
            input=f"问题：{question}\n\n资料：\n{context}",
        )
```

## 16. 权限与安全

- API key 只放后端 `.env`，前端不暴露。
- PDF 文件通过后端鉴权后读取，不直接暴露任意本地路径。
- 飞书 app_secret 加密或仅保存在环境变量。
- 日志中不要打印完整 API key、飞书 token、研报全文。
- 用户输入的本地导入路径需做白名单或配置限制，避免任意文件读取。

## 17. 任务状态

统一 `jobs` 表替代内存 dict，支持服务重启后恢复状态。

状态：

- queued
- running
- succeeded
- failed
- canceled

任务类型：

- feishu_sync
- local_ingest
- pdf_parse
- title_translate
- summarize
- embed
- full_translate

前端任务中心显示：

- 当前文件。
- 总数/成功/失败/跳过。
- 错误详情。
- 重新运行按钮。

## 18. 里程碑计划

### Milestone 1：基础骨架

- FastAPI + PostgreSQL + Alembic 初始化。
- React 三栏布局。
- 本地 PDF 导入。
- 研报列表和 PDF 预览。

### Milestone 2：AI 基础能力

- `financial-llm-kit` 包。
- 标题翻译。
- 研报摘要。
- 全文翻译。
- 当前研报对话。

### Milestone 3：检索与全库问答

- chunk 分块。
- pgvector。
- hybrid search。
- 全库问答带引用。

### Milestone 4：飞书同步

- 飞书 connector。
- 同步源配置。
- 定时任务。
- 增量下载和去重。

### Milestone 5：笔记与知识沉淀

- 收藏/重要标记。
- 标签。
- Markdown 笔记。
- 笔记关联研报和引用片段。

## 19. 需要确认的问题

1. 飞书云盘同步使用企业自建应用还是个人授权？这会影响 token 获取和目录权限。
2. 研报 PDF 是否只给你个人使用？如果后续多人使用，需要提前设计用户表和权限。
3. 是否允许把研报全文发送给 AIHUB 模型？如果有合规限制，需要做脱敏或只处理摘要/片段。
4. embedding 模型是否已在 AIHUB 可用？如果不可用，需要选择本地 embedding 或其他兼容服务。
5. 文件存储是否只放本机磁盘，还是未来要接 MinIO/S3？

