@echo off
cd /d E:\github_project\financial_workbench\backend
set PYTHONPATH=E:\github_project\financial_workbench\packages\financial_llm_kit;E:\github_project\financial_workbench\backend
set DATABASE_URL=postgresql://postgres:postgres@localhost:5432/financial_workbench
set REPORT_STORAGE_DIR=E:/financial_workbench_data/reports
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
