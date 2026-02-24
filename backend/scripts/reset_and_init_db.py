"""清空数据库并用 init-db.sql 初始化。从 backend 目录运行：python scripts/reset_and_init_db.py"""
import os
import sys
import subprocess

# 确保 backend 为当前工作目录并加入 path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(backend_dir)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from dotenv import load_dotenv

load_dotenv(os.path.join(backend_dir, ".env"))

DATABASE_URL = os.getenv("DATABASE_URL") or os.getenv("SQLALCHEMY_DATABASE_URI")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL 或 SQLALCHEMY_DATABASE_URI 未在 .env 中设置")
    sys.exit(1)

INIT_SQL_PATH = os.path.join(backend_dir, "init-db.sql")
if not os.path.isfile(INIT_SQL_PATH):
    print(f"ERROR: 未找到 {INIT_SQL_PATH}")
    sys.exit(1)


def parse_pg_url(url):
    """解析 postgresql://user:pass@host:port/dbname 为字典。"""
    # 支持 postgresql:// 或 postgres://
    url = url.replace("postgresql://", "").replace("postgres://", "")
    auth, rest = url.split("@", 1)
    user, password = auth.split(":", 1)
    host_port, dbname = rest.split("/", 1)
    if ":" in host_port:
        host, port = host_port.rsplit(":", 1)
    else:
        host, port = host_port, "5432"
    return {
        "host": host,
        "port": int(port),
        "user": user,
        "password": password,
        "dbname": dbname.split("?")[0],
    }


def main():
    print("=" * 60)
    print("清库并执行 init-db.sql")
    print("=" * 60)
    params = parse_pg_url(DATABASE_URL)
    dbname = params["dbname"]

    # 1. 清库：DROP SCHEMA public CASCADE; CREATE SCHEMA public
    print(f"\n[1/2] 连接数据库 {params['host']}:{params['port']}/{dbname} ...")
    try:
        conn = psycopg2.connect(
            host=params["host"],
            port=params["port"],
            user=params["user"],
            password=params["password"],
            dbname=dbname,
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
    except Exception as e:
        print(f"[ERROR] 连接失败: {e}")
        return 1

    print("      清空 public schema (DROP SCHEMA public CASCADE) ...")
    try:
        cur.execute("DROP SCHEMA IF EXISTS public CASCADE;")
        cur.execute("CREATE SCHEMA public;")
        cur.execute("GRANT ALL ON SCHEMA public TO postgres;")
        cur.execute("GRANT ALL ON SCHEMA public TO public;")
        print("      [OK] 清库完成")
    except Exception as e:
        print(f"[ERROR] 清库失败: {e}")
        cur.close()
        conn.close()
        return 1

    # 2. 执行 init-db.sql（优先用 psql -f，否则按语句执行）
    print(f"\n[2/2] 执行 {INIT_SQL_PATH} ...")
    env = os.environ.copy()
    env["PGPASSWORD"] = params["password"]
    psql_cmd = [
        "psql", "-h", params["host"], "-p", str(params["port"]),
        "-U", params["user"], "-d", dbname, "-v", "ON_ERROR_STOP=1", "-f", INIT_SQL_PATH,
    ]
    try:
        r = subprocess.run(psql_cmd, env=env, capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            print("      [OK] psql 执行完成")
        else:
            print("      [WARN] psql 未找到或执行失败，改用 Python 逐条执行")
            raise FileNotFoundError("psql")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        with open(INIT_SQL_PATH, "r", encoding="utf-8") as f:
            content = f.read()
        content = content.replace("\r\n", "\n").replace("\r", "\n")
        statements = []
        buf = []
        for line in content.splitlines(keepends=True):
            buf.append(line)
        if line.rstrip().endswith(";"):
            stmt = "".join(buf).strip()
            # 去掉首尾空白和仅由注释/空行组成的部分，保留可执行语句
            stmt_clean = "\n".join(
                ln for ln in stmt.split("\n")
                if ln.strip() and not ln.strip().startswith("--")
            ).strip()
            if stmt_clean:
                statements.append(stmt_clean)
            buf = []
    if buf:
        stmt = "".join(buf).strip()
        stmt_clean = "\n".join(
            ln for ln in stmt.split("\n")
            if ln.strip() and not ln.strip().startswith("--")
        ).strip()
        if stmt_clean:
            statements.append(stmt_clean)
        executed = 0
        for stmt in statements:
            stmt = stmt.strip()
            if not stmt:
                continue
            try:
                cur.execute(stmt)
                executed += 1
            except Exception as e:
                print(f"      [WARN] 执行语句失败: {e}")
                print(f"      语句摘要: {stmt[:80]}...")
        print(f"      [OK] 已执行 {executed} 条语句")
    cur.close()
    conn.close()
    print("\n" + "=" * 60)
    print("数据库已清空并已用 init-db.sql 初始化完成")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
