"""Application factory."""
import os
import logging
from flask import Flask, send_from_directory, abort
from dotenv import load_dotenv

from app.config import get_config, config_by_name
from app.extensions import db, migrate, jwt, cors, limiter, socketio
from app.utils.response import api_error


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application."""
    # 先加载 cwd 的 .env，再加载 backend 目录的 .env（后者覆盖，保证本地开发配置正确）
    load_dotenv()
    backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    load_dotenv(os.path.join(backend_root, ".env"))

    app = Flask(__name__)
    config_class = config_by_name.get(config_name, get_config()) if config_name else get_config()
    app.config.from_object(config_class)
    
    # 配置日志系统（按天分割，保留15天）
    from app.utils.logging_config import setup_logging
    setup_logging(app)
    
    app.logger.info("=" * 60)
    app.logger.info(f"应用启动: config={config_class.__name__}, env={app.config.get('ENV')}")
    app.logger.info(f"数据库: {app.config.get('SQLALCHEMY_DATABASE_URI', '').split('@')[-1] if '@' in app.config.get('SQLALCHEMY_DATABASE_URI', '') else app.config.get('SQLALCHEMY_DATABASE_URI', '')}")
    app.logger.info(f"Redis: {app.config.get('REDIS_URL')}")
    app.logger.info("=" * 60)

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
        
        # 启动时清理qt_runner残留状态，避免执行旧请求
        _cleanup_qt_runner_state(app)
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
        from werkzeug.exceptions import HTTPException
        import traceback
        import logging

        # HTTPException（如 NotFound 404）按原状态码返回
        if isinstance(e, HTTPException):
            return e.get_response()
        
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

    # Initialize SocketIO for real-time updates
    socketio.init_app(app)
    from app.websocket import ws_manager, init_socketio_events
    ws_manager.init_app(socketio)
    init_socketio_events(socketio)
    app.logger.info("[WebSocket] SocketIO initialized")

    return app


def _cleanup_qt_runner_state(app):
    """
    项目启动时清理qt_runner残留状态：
    1. 删除.qt_runner.pid文件，避免误判runner进程状态
    2. 将所有pending状态的Qt执行记录标记为cancelled
    """
    import logging
    logger = logging.getLogger(__name__)
    
    # 1. 删除PID文件
    pid_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".qt_runner.pid")
    try:
        if os.path.isfile(pid_file):
            os.remove(pid_file)
            logger.info("[启动清理] 已删除.qt_runner.pid文件")
    except Exception as e:
        logger.warning(f"[启动清理] 删除.qt_runner.pid失败: {e}")
    
    # 2. 取消所有pending状态的Qt执行记录（调用时已在app_context内）
    try:
        from app.models import QtExecutionRecord
        from app.extensions import db
        
        pending_count = QtExecutionRecord.query.filter_by(status="pending").count()
        if pending_count > 0:
            QtExecutionRecord.query.filter_by(status="pending").update({
                "status": "cancelled",
                "error_message": "服务重启，自动取消未执行的请求"
            })
            db.session.commit()
            logger.info(f"[启动清理] 已取消 {pending_count} 个pending状态的Qt执行记录")
    except Exception as e:
        logger.warning(f"[启动清理] 清理pending执行记录失败: {e}")
