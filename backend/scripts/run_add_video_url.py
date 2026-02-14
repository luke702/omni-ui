"""Run migration: add video_url to execution_records."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
except Exception:
    pass

uri = os.environ.get("DATABASE_URL") or os.environ.get("SQLALCHEMY_DATABASE_URI")
if not uri:
    print("No DATABASE_URL or SQLALCHEMY_DATABASE_URI")
    sys.exit(1)

import psycopg2
conn = psycopg2.connect(uri)
cur = conn.cursor()
cur.execute("ALTER TABLE execution_records ADD COLUMN IF NOT EXISTS video_url VARCHAR(500);")
conn.commit()
cur.close()
conn.close()
print("Migration done: video_url column added.")
