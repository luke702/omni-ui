"""日志配置模块 - 按天分割，最多保留15天."""
import os
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path


def setup_logging(app):
    """
    配置应用日志系统.
    
    - 按天分割日志文件
    - 最多保留15天
    - 日志路径：项目根目录/logs/
    """
    # 获取项目根目录（backend的上级目录）
    project_root = Path(__file__).parent.parent.parent.parent
    logs_dir = project_root / "logs"
    
    # 确保日志目录存在
    logs_dir.mkdir(exist_ok=True)
    
    # 日志级别
    log_level = getattr(logging, app.config.get('LOG_LEVEL', 'INFO'))
    
    # 日志格式
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Flask 应用日志
    app_log_file = logs_dir / "app.log"
    app_handler = TimedRotatingFileHandler(
        filename=str(app_log_file),
        when='midnight',  # 每天午夜分割
        interval=1,
        backupCount=15,  # 保留15天
        encoding='utf-8'
    )
    app_handler.setLevel(log_level)
    app_handler.setFormatter(formatter)
    app_handler.suffix = "%Y-%m-%d"  # 日志文件后缀格式
    
    # 错误日志（单独记录 ERROR 级别）
    error_log_file = logs_dir / "error.log"
    error_handler = TimedRotatingFileHandler(
        filename=str(error_log_file),
        when='midnight',
        interval=1,
        backupCount=15,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    error_handler.suffix = "%Y-%m-%d"
    
    # 配置 Flask 应用日志
    app.logger.handlers.clear()  # 清除默认处理器
    app.logger.addHandler(app_handler)
    app.logger.addHandler(error_handler)
    app.logger.setLevel(log_level)
    
    # 配置根日志记录器（捕获所有模块日志）
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(app_handler)
    root_logger.addHandler(error_handler)
    root_logger.setLevel(log_level)
    
    # 控制台输出（保留，方便开发调试）
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    app.logger.addHandler(console_handler)
    root_logger.addHandler(console_handler)
    
    app.logger.info(f"日志系统已初始化，日志目录: {logs_dir}")
    app.logger.info(f"日志级别: {logging.getLevelName(log_level)}")
    
    return logs_dir


def setup_celery_logging(logs_dir=None):
    """
    配置 Celery Worker 日志.
    
    Args:
        logs_dir: 日志目录路径，如果为 None 则自动计算
    """
    if logs_dir is None:
        # 计算项目根目录
        current_file = Path(__file__)
        if 'backend' in current_file.parts:
            backend_index = current_file.parts.index('backend')
            project_root = Path(*current_file.parts[:backend_index])
        else:
            project_root = current_file.parent.parent.parent.parent
        logs_dir = project_root / "logs"
    
    logs_dir = Path(logs_dir)
    logs_dir.mkdir(exist_ok=True)
    
    # 日志格式
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s [%(processName)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Celery Worker 日志
    celery_log_file = logs_dir / "celery.log"
    celery_handler = TimedRotatingFileHandler(
        filename=str(celery_log_file),
        when='midnight',
        interval=1,
        backupCount=15,
        encoding='utf-8'
    )
    celery_handler.setFormatter(formatter)
    celery_handler.suffix = "%Y-%m-%d"
    
    # Celery 错误日志
    celery_error_file = logs_dir / "celery_error.log"
    celery_error_handler = TimedRotatingFileHandler(
        filename=str(celery_error_file),
        when='midnight',
        interval=1,
        backupCount=15,
        encoding='utf-8'
    )
    celery_error_handler.setLevel(logging.ERROR)
    celery_error_handler.setFormatter(formatter)
    celery_error_handler.suffix = "%Y-%m-%d"
    
    # 配置 Celery 日志
    celery_logger = logging.getLogger('celery')
    celery_logger.handlers.clear()
    celery_logger.addHandler(celery_handler)
    celery_logger.addHandler(celery_error_handler)
    celery_logger.setLevel(logging.INFO)
    
    # 控制台输出
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    celery_logger.addHandler(console_handler)
    
    print(f"Celery 日志系统已初始化，日志目录: {logs_dir}")
    
    return logs_dir
