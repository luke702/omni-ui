"""Run migrate_projects_simplify.sql using SQLALCHEMY_DATABASE_URI from env."""
import os
import sys

# load .env from backend root
backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_root)
os.chdir(backend_root)

from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import create_engine, text

uri = os.getenv("SQLALCHEMY_DATABASE_URI") or os.getenv("DATABASE_URL")
if not uri:
    print("ERROR: Set SQLALCHEMY_DATABASE_URI or DATABASE_URL")
    sys.exit(1)

sql_path = os.path.join(os.path.dirname(__file__), "migrate_projects_simplify.sql")
with open(sql_path, "r", encoding="utf-8") as f:
    sql = f.read()

engine = create_engine(uri)
with engine.connect() as conn:
    for raw in sql.split(";"):
        stmt = raw.strip()
        # 去掉行首注释后再判断是否为空
        lines = [L for L in stmt.split("\n") if L.strip() and not L.strip().startswith("--")]
        stmt = "\n".join(lines)
        if not stmt:
            continue
        print("Executing:", stmt[:70] + "..." if len(stmt) > 70 else stmt)
        conn.execute(text(stmt))
    conn.commit()
print("Migration done.")
