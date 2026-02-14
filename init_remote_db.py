"""初始化远程数据库"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import sys
import io

# 设置标准输出编码为UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 远程服务器配置
HOST = "192.168.1.152"
PORT = 5432
ADMIN_USER = "postgres"
ADMIN_PASSWORD = "postgres"
DB_NAME = "ai_test_platform"

def init_database():
    """初始化数据库"""
    print("=" * 60)
    print("初始化远程数据库")
    print("=" * 60)

    # 1. 连接到 postgres 数据库
    print(f"\n[1/3] 连接到 PostgreSQL 服务器 {HOST}:{PORT}...")
    try:
        conn = psycopg2.connect(
            host=HOST,
            port=PORT,
            user=ADMIN_USER,
            password=ADMIN_PASSWORD,
            database="postgres"
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        print("[OK] 连接成功")
    except Exception as e:
        print(f"[ERROR] 连接失败: {e}")
        return False

    # 2. 创建数据库（如果不存在）
    print(f"\n[2/3] 创建数据库 {DB_NAME}...")
    try:
        cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{DB_NAME}'")
        exists = cursor.fetchone()

        if exists:
            print(f"[INFO] 数据库 {DB_NAME} 已存在")
        else:
            cursor.execute(f"CREATE DATABASE {DB_NAME}")
            print(f"[OK] 数据库 {DB_NAME} 创建成功")
    except Exception as e:
        print(f"[ERROR] 创建数据库失败: {e}")
        cursor.close()
        conn.close()
        return False

    cursor.close()
    conn.close()

    # 3. 连接到新数据库并创建 pgvector 扩展
    print(f"\n[3/3] 创建 pgvector 扩展...")
    try:
        conn = psycopg2.connect(
            host=HOST,
            port=PORT,
            user=ADMIN_USER,
            password=ADMIN_PASSWORD,
            database=DB_NAME
        )
        cursor = conn.cursor()

        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.commit()
        print("[OK] pgvector 扩展创建成功")

        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[WARN] 创建 pgvector 扩展失败（可能不支持）: {e}")
        print("   项目仍可运行，但向量搜索功能将不可用")

    print("\n" + "=" * 60)
    print("[OK] 数据库初始化完成")
    print("=" * 60)
    return True

if __name__ == "__main__":
    if init_database():
        sys.exit(0)
    else:
        sys.exit(1)
