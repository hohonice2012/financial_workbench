# 🔧 紧急修复：.env 配置文件

## ❌ 问题

你的 `backend/.env` 文件使用了旧的OpenAI配置，需要更新为豆包API配置。

## ✅ 解决方案

**请用记事本打开 `backend/.env` 文件，替换为以下内容：**

```env
# 数据库配置
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/research_reports

# 豆包API配置（重要！）
OPENAI_API_KEY=e2830736-b33d-41ec-8bb3-dd00fbfadf0e
OPENAI_BASE_URL=https://aihub.gz4399.com/v1
OPENAI_MODEL=Doubao-pro-32k

# 是否启用embedding功能（豆包不支持，保持false）
ENABLE_EMBEDDINGS=false

# Redis配置
REDIS_URL=redis://localhost:6379/0

# 应用配置
REPORTS_BASE_PATH=e:\MyWealthLifeProject\OverseasAnalystReport
WATCH_FOLDERS=["e:\\MyWealthLifeProject\\OverseasAnalystReport"]

# API配置
API_V1_PREFIX=/api
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# 分页配置
DEFAULT_PAGE_SIZE=20
MAX_PAGE_SIZE=100
```

## 📝 快速修复步骤

1. **打开文件**：
   ```bash
   notepad backend\.env
   ```

2. **删除所有内容**

3. **粘贴上面的配置**

4. **保存文件** (Ctrl+S)

5. **重启后端**：
   ```bash
   # 在PowerShell中按 Ctrl+C 停止
   # 然后重新运行
   uvicorn app.main:app --reload
   ```

6. **验证配置**：
   ```bash
   python check_config.py
   ```
   
   应该看到：
   ```
   API Key: e2830736-b33d-41ec-8...fbfadf0e
   Base URL: https://aihub.gz4399.com/v1
   Model: Doubao-pro-32k
   ```

## ⚠️ 重要提示

- **关键配置项**：
  - `OPENAI_API_KEY` - 必须是豆包的key
  - `OPENAI_BASE_URL` - 必须是豆包的URL
  - `OPENAI_MODEL` - 必须是豆包的模型名

- **如果不存在 `.env` 文件**，请创建一个新文件。
