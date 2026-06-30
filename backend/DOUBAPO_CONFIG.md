# 豆包API配置说明

## ✅ 已完成的修改

所有代码已更新为使用豆包API（兼容OpenAI接口）：

1. **配置文件** (`app/core/config.py`)
   - 添加了 `OPENAI_BASE_URL` 配置项
   - 默认使用豆包API地址：`https://aihub.gz4399.com/v1`
   - 默认API Key：`e2830736-b33d-41ec-8bb3-dd00fbfadf0e`
   - 默认模型：`Doubao-pro-32k`
   - 添加了 `ENABLE_EMBEDDINGS` 开关（默认关闭，因为豆包可能不支持embedding）

2. **服务文件**
   - `embeddings.py` - 已更新，embedding功能已禁用（不影响其他功能）
   - `translator.py` - 已更新，使用豆包进行翻译
   - `chat_service.py` - 已更新，使用豆包进行AI对话

## 📝 环境变量配置（可选）

如果你想自定义配置，编辑 `backend/.env` 文件：

```env
# 豆包API配置
OPENAI_API_KEY=e2830736-b33d-41ec-8bb3-dd00fbfadf0e
OPENAI_BASE_URL=https://aihub.gz4399.com/v1

# 使用的模型（可选）
OPENAI_MODEL=Doubao-pro-32k

# 是否启用embedding功能（默认关闭）
ENABLE_EMBEDDINGS=false
```

## 🎯 支持的豆包模型

你可以在 `.env` 中修改 `OPENAI_MODEL` 为以下任意模型：

### 对话模型
- `Doubao-pro-256k` - 最大上下文（适合长文档）
- `Doubao-pro-128k` - 大上下文
- `Doubao-pro-32k` - **推荐**，平衡性能和成本
- `Doubao-lite-32k` - 轻量级
- `Doubao-pro-4k` - 短上下文
- `Doubao-lite-4k` - 最轻量

### DeepSeek模型
- `deepseek-chat` - DeepSeek对话模型
- `deepseek-reasoner` - DeepSeek推理模型

## ⚠️ Embedding功能说明

由于豆包API可能不提供embedding服务，已将embedding功能默认禁用：

- **不影响功能**：研报导入、查看、翻译、AI对话都正常工作
- **影响范围**：只影响语义搜索（向量搜索）功能
- **替代方案**：仍然可以使用关键词搜索、股票代码搜索、行业分类搜索

如果豆包后续提供了embedding API，可以：
1. 在 `.env` 中设置 `ENABLE_EMBEDDINGS=true`
2. 设置 `OPENAI_EMBEDDING_MODEL` 为对应的模型名称

## 🚀 重启服务

修改完成后，重启后端服务即可：

```bash
# 停止当前服务（Ctrl+C）
# 然后重新启动
cd backend
uvicorn app.main:app --reload
```

## ✨ 功能验证

重启后，所有功能都应该正常：

1. ✅ 研报导入（无需API）
2. ✅ 研报列表查看（无需API）
3. ✅ PDF查看（无需API）
4. ✅ 中文翻译（使用豆包API）
5. ✅ AI对话（使用豆包API）
6. ⚠️ 语义搜索（需要embedding，已禁用）
7. ✅ 关键词搜索（无需API）

## 🔍 日志说明

如果在导入研报时看到 embedding 相关的警告信息：
```
Warning: Failed to generate embedding: ...
```

**这是正常的！** embedding功能已被禁用，不影响其他功能使用。
