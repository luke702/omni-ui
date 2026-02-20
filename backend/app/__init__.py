"""Application factory."""
import os
from flask import Flask, send_from_directory
from dotenv import load_dotenv

from app.config import get_config, config_by_name
from app.extensions import db, migrate, jwt, cors, limiter
from app.utils.response import api_error


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application."""
    load_dotenv()

    app = Flask(__name__)
    config_class = config_by_name.get(config_name, get_config()) if config_name else get_config()
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    with app.app_context():
        if os.getenv("BOOTSTRAP_DB") == "1":
            from app import models  # noqa: F401
            try:
                db.create_all()
            except Exception as exc:
                # PostgreSQL 无 pgvector 或 SQLite 等无法建 step_vectors 时，逐表创建并跳过 step_vectors
                for tbl in db.metadata.sorted_tables:
                    if tbl.name == "step_vectors":
                        continue
                    try:
                        tbl.create(db.engine, checkfirst=True)
                    except Exception:
                        pass
        # 启动时自动执行 sql/ 下未应用过的脚本，保持表结构与代码同步
        from app.db_sql import run_sql_migrations
        run_sql_migrations(app)
    jwt.init_app(app)

    # JWT 错误处理器 - 统一返回 401 状态码
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        from flask import jsonify
        return jsonify(api_error("Token has expired", code=401)), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        from flask import jsonify
        return jsonify(api_error("Invalid token", code=401)), 401

    @jwt.unauthorized_loader
    def unauthorized_callback(reason):
        from flask import jsonify
        return jsonify(api_error(reason or "Authorization required", code=401)), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        from flask import jsonify
        return jsonify(api_error("Token has been revoked", code=401)), 401

    @jwt.needs_fresh_token_loader
    def needs_fresh_token_callback(jwt_header, jwt_payload):
        from flask import jsonify
        return jsonify(api_error("Fresh token required", code=401)), 401

    # 全局异常处理器 - 捕获未处理的认证异常
    @app.errorhandler(Exception)
    def handle_exception(e):
        from flask import jsonify
        import traceback
        import logging
        
        # 记录异常日志
        logging.error(f"Unhandled exception: {str(e)}")
        logging.error(traceback.format_exc())
        
        # 如果是JWT相关的异常，返回401
        if "JWT" in str(type(e)) or "token" in str(e).lower():
            return jsonify(api_error("Authentication failed", code=401)), 401
            
        # 其他异常返回500
        return jsonify(api_error("Internal server error", code=500)), 500

    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})
    limiter.init_app(app)

    from app.api import api_blueprint
    app.register_blueprint(api_blueprint, url_prefix="/api/v1")

    @app.route("/health")
    def health_legacy():
        return {"status": "ok"}

    # 本地执行截图：从 backend/static/executions 提供（与 LocalScreenshotStore 一致）
    _backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _screenshot_dir = os.path.join(_backend_root, app.config.get("SCREENSHOT_STORAGE_PATH", "static/executions"))

    @app.route("/static/executions/<path:path>")
    def serve_execution_static(path):
        return send_from_directory(_screenshot_dir, path)

    _qt_screenshot_dir = os.path.join(_backend_root, "static", "qt_executions")
    @app.route("/static/qt_executions/<path:path>")
    def serve_qt_execution_static(path):
        return send_from_directory(_qt_screenshot_dir, path)

    return app
