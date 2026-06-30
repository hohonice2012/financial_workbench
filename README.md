# 金融研报工作台

第一版 MVP 包含 PDF 导入、研报阅读、全文/摘要/翻译、AI 问答、检索、笔记、标签、任务中心和飞书云盘同步入口。

## 快速启动

1. 复制环境变量：

```powershell
Copy-Item .env.example .env
```

2. 按需填写 `.env` 中的 `AIHUB_API_KEY`、`FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_ROOT_FOLDER_TOKEN`。

3. 启动：

```powershell
docker compose up --build
```

4. 打开：

- 前端：http://localhost:5173
- 后端 API：http://localhost:8000/docs

## 本机开发

后端：

```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

前端：

```powershell
cd frontend
npm install
npm run dev
```

无 `AIHUB_API_KEY` 时，PDF 导入、阅读、搜索、笔记仍可使用；标题翻译、摘要、全文翻译和 AI 问答会返回明确配置提示。
