import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

db_url = os.environ.get('DATABASE_URL') or os.environ.get('SQLALCHEMY_DATABASE_URI')
print(f"DB URL: {db_url[:30]}...")

engine = create_engine(db_url)

with engine.connect() as conn:
    # 查看当前状态
    result = conn.execute(text("""
        SELECT id, status, video_url, created_at 
        FROM qt_execution_records 
        ORDER BY created_at DESC 
        LIMIT 5
    """))
    rows = result.fetchall()
    print(f"\nCurrent execution records:")
    for row in rows:
        print(f"  ID: {row[0]}, Status: {row[1]}, VideoURL: {row[2]}, Created: {row[3]}")
    
    # 修复状态：将所有 running/pending 改为 failed
    conn.execute(text("""
        UPDATE qt_execution_records 
        SET status = 'failed', error_message = '执行中断或状态未更新'
        WHERE status IN ('running', 'pending')
    """))
    conn.commit()
    print("\nFixed all running/pending records to failed")
    
    # 验证修复结果
    result = conn.execute(text("""
        SELECT id, status, error_message 
        FROM qt_execution_records 
        ORDER BY created_at DESC 
        LIMIT 5
    """))
    rows = result.fetchall()
    print(f"\nAfter fix:")
    for row in rows:
        print(f"  ID: {row[0][:8]}..., Status: {row[1]}, Error: {row[2]}")
