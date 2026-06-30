#!/usr/bin/env python
"""
自动修复 .env 配置文件

运行: python fix_env.py
"""

import os

# 正确的配置内容
CORRECT_ENV_CONTENT = """# 数据库配置
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/research_reports

# 豆包API配置（重要！）
OPENAI_API_KEY=e2830736-b33d-41ec-8bb3-dd00fbfadf0e
OPENAI_BASE_URL=https://aihub.gz4399.com/v1
OPENAI_MODEL=Doubao-pro-32k
ENABLE_EMBEDDINGS=false

# Redis配置
REDIS_URL=redis://localhost:6379/0

# 应用配置
REPORTS_BASE_PATH=e:\\MyWealthLifeProject\\OverseasAnalystReport
WATCH_FOLDERS=["e:\\\\MyWealthLifeProject\\\\OverseasAnalystReport"]

# API配置
API_V1_PREFIX=/api
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# 分页配置
DEFAULT_PAGE_SIZE=20
MAX_PAGE_SIZE=100
"""

env_path = ".env"

print("=" * 60)
print("修复 .env 配置文件")
print("=" * 60)

try:
    # 备份旧文件
    if os.path.exists(env_path):
        backup_path = ".env.backup"
        with open(env_path, 'r', encoding='utf-8') as f:
            old_content = f.read()
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(old_content)
        print(f"[OK] Backed up old config to: {backup_path}")
    
    # 写入新配置
    with open(env_path, 'w', encoding='utf-8') as f:
        f.write(CORRECT_ENV_CONTENT)
    
    print(f"[OK] Created new config file: {env_path}")
    print("\nNew config content:")
    print("-" * 60)
    print(CORRECT_ENV_CONTENT)
    print("-" * 60)
    
    print("\n[SUCCESS] Fix completed!")
    print("\nNext steps:")
    print("1. Restart backend (Ctrl+C, then uvicorn app.main:app --reload)")
    print("2. Run: python check_config.py to verify")
    
except Exception as e:
    print(f"\n[ERROR] Fix failed: {e}")
    print("\nPlease manually edit .env file with the content shown above.")
