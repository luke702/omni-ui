"""
SQL 脚本管理：启动时自动执行 sql/ 目录下未应用过的脚本，使表结构与代码同步。
脚本按文件名排序执行（建议命名：001_xxx.sql, 002_xxx.sql）。
执行记录保存在 schema_migrations 表中。
"""
import os
import re
from datetime import datetime

from sqlalchemy import text


def _sql_dir(app):
    """sql 目录：与 app 同级的 sql 文件夹。"""
    app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(app_root, "sql")


def _ensure_migrations_table(engine):
    """确保 schema_migrations 表存在。"""
    # 兼容 PostgreSQL / SQLite
    create_sql = """
    CREATE TABLE IF NOT EXISTS schema_migrations (
        script_name VARCHAR(255) PRIMARY KEY,
        applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    with engine.connect() as conn:
        for stmt in _split_sql(create_sql):
            if stmt:
                conn.execute(text(stmt))
        conn.commit()


def _split_sql(content: str):
    """按分号拆成多条 SQL，去掉空语句和仅注释的语句。
    
    支持 PostgreSQL 的 DO $$ ... END $$ 块（块内分号不作为分隔符）。
    """
    statements = []
    current_stmt = []
    in_dollar_block = False
    
    for line in content.splitlines():
        stripped = line.strip()
        
        # 跳过空行和纯注释行
        if not stripped or stripped.startswith("--"):
            continue
        
        # 检测 $$ 块的开始和结束
        dollar_count = stripped.count("$$")
        if dollar_count > 0:
            if not in_dollar_block:
                # 进入 $$ 块
                in_dollar_block = True
                current_stmt.append(stripped)
                # 检查是否在同一行结束（如 DO $$ ... $$;）
                if dollar_count >= 2:
                    in_dollar_block = False
                    if stripped.endswith(";"):
                        statements.append(" ".join(current_stmt).rstrip(";"))
                        current_stmt = []
                continue
            else:
                # 在 $$ 块中，检查是否结束
                current_stmt.append(stripped)
                if dollar_count >= 2 or "END $$" in stripped.upper() or stripped.rstrip().endswith("$$;"):
                    in_dollar_block = False
                    if stripped.rstrip().endswith(";"):
                        statements.append(" ".join(current_stmt).rstrip(";"))
                        current_stmt = []
                continue
        
        # 在 $$ 块内部，整行添加
        if in_dollar_block:
            current_stmt.append(stripped)
            continue
        
        # 普通语句处理
        if stripped.endswith(";"):
            current_stmt.append(stripped.rstrip(";"))
            statements.append(" ".join(current_stmt))
            current_stmt = []
        else:
            current_stmt.append(stripped)
    
    # 处理最后未结束的语句
    if current_stmt:
        statements.append(" ".join(current_stmt))
    
    return statements


def _get_applied_scripts(engine):
    """已应用的脚本名集合。"""
    with engine.connect() as conn:
        r = conn.execute(text("SELECT script_name FROM schema_migrations"))
        return {row[0] for row in r}


def _apply_script(engine, script_name: str, content: str):
    """执行脚本内容并写入 schema_migrations。"""
    with engine.begin() as conn:
        for stmt in _split_sql(content):
            if stmt:
                conn.execute(text(stmt))
        conn.execute(
            text(
                "INSERT INTO schema_migrations (script_name, applied_at) VALUES (:name, :at)"
            ),
            {"name": script_name, "at": datetime.utcnow()},
        )


def run_sql_migrations(app):
    """
    扫描 sql/ 目录下所有 .sql 文件，按文件名排序，对未在 schema_migrations 中记录的脚本依次执行。
    在 create_app 中、db 初始化之后调用。
    """
    from app.extensions import db
    sql_dir = _sql_dir(app)
    if not os.path.isdir(sql_dir):
        return
    with app.app_context():
        engine = db.engine
    _ensure_migrations_table(engine)
    applied = _get_applied_scripts(engine)
    files = sorted(f for f in os.listdir(sql_dir) if f.endswith(".sql"))
    for filename in files:
        if filename in applied:
            continue
        path = os.path.join(sql_dir, filename)
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            _apply_script(engine, filename, content)
            app.logger.info("SQL migration applied: %s", filename)
        except Exception as e:
            app.logger.exception("SQL migration failed %s: %s", filename, e)
            raise
