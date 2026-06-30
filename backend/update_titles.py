#!/usr/bin/env python
"""
更新所有研报标题为完整文件名

运行: python update_titles.py
"""

import re
from app.core.database import SessionLocal
from app.models.report import Report

def clean_filename_for_title(filename: str) -> str:
    """
    清理文件名用作标题
    """
    # 移除 .pdf 扩展名
    title = filename.replace('.pdf', '')
    
    # 移除末尾的重复编号如 " (1)", " (2)" 等
    title = re.sub(r'\s*\(\d+\)$', '', title)
    
    return title.strip()

def update_all_titles():
    """
    更新所有研报的标题为完整文件名
    """
    db = SessionLocal()
    
    try:
        # 获取所有研报
        reports = db.query(Report).all()
        total = len(reports)
        
        print(f"找到 {total} 篇研报")
        print("开始更新标题...")
        print("-" * 60)
        
        updated = 0
        for i, report in enumerate(reports, 1):
            old_title = report.title
            new_title = clean_filename_for_title(report.filename)
            
            if old_title != new_title:
                report.title = new_title
                updated += 1
                print(f"[{i}/{total}] 更新: {report.filename}")
                print(f"  旧标题: {old_title}")
                print(f"  新标题: {new_title}")
                print()
            else:
                print(f"[{i}/{total}] 跳过: {report.filename} (标题已是最新)")
        
        # 提交更改
        db.commit()
        
        print("-" * 60)
        print(f"✓ 完成！")
        print(f"  总数: {total}")
        print(f"  更新: {updated}")
        print(f"  跳过: {total - updated}")
        
    except Exception as e:
        db.rollback()
        print(f"✗ 错误: {str(e)}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("=" * 60)
    print("更新研报标题")
    print("=" * 60)
    print()
    
    try:
        update_all_titles()
        print()
        print("现在刷新浏览器，就能看到完整的文件名作为标题了！")
    except Exception as e:
        print(f"\n错误: {str(e)}")
        print("\n请确保:")
        print("1. 数据库正在运行 (docker-compose ps)")
        print("2. 后端服务已停止 (避免冲突)")
