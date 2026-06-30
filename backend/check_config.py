#!/usr/bin/env python
"""
检查当前应用配置

运行: python check_config.py
"""

from app.core.config import settings

print("=" * 60)
print("当前应用配置")
print("=" * 60)

print(f"\n【AI API配置】")
print(f"  API Key: {settings.OPENAI_API_KEY[:20]}...{settings.OPENAI_API_KEY[-10:]}")
print(f"  Base URL: {settings.OPENAI_BASE_URL}")
print(f"  Model: {settings.OPENAI_MODEL}")
print(f"  Embedding Model: {settings.OPENAI_EMBEDDING_MODEL}")
print(f"  Enable Embeddings: {settings.ENABLE_EMBEDDINGS}")

print(f"\n【数据库配置】")
print(f"  Database URL: {settings.DATABASE_URL}")

print(f"\n【Redis配置】")
print(f"  Redis URL: {settings.REDIS_URL}")

print(f"\n【应用配置】")
print(f"  Reports Base Path: {settings.REPORTS_BASE_PATH}")
print(f"  API Prefix: {settings.API_V1_PREFIX}")

print("\n" + "=" * 60)
print("配置检查完成")
print("=" * 60)
