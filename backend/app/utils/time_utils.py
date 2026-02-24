"""时间工具函数 - 使用本地/配置时区，避免页面时间少 8 小时"""
from datetime import datetime, timezone, timedelta


def _app_timezone():
    """获取应用时区（用于 API 返回时间）。优先 TZ/APP_TIMEZONE，默认 Asia/Shanghai。"""
    try:
        from flask import current_app
        tz_name = current_app.config.get("APP_TIMEZONE", "Asia/Shanghai")
    except Exception:
        import os
        tz_name = os.getenv("TZ") or os.getenv("APP_TIMEZONE", "Asia/Shanghai")
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(tz_name)
    except ImportError:
        if "Shanghai" in tz_name or "Beijing" in tz_name or tz_name == "CST":
            return timezone(timedelta(hours=8))
        return timezone.utc


def get_local_now():
    """获取当前本地时间（替代 datetime.utcnow()）。DB 中执行相关时间仍用 UTC，由 format_datetime_for_api 在接口层转为应用时区。"""
    return datetime.now()


def format_datetime_for_api(dt):
    """将 DB 中的 datetime 转为 API 返回的 ISO 字符串（应用时区）。
    若 DB 存的是 UTC（如 executor 的 utcnow），会先按 UTC 再转为应用时区。"""
    if dt is None:
        return None
    if getattr(dt, "tzinfo", None) is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_app_timezone()).isoformat()


def to_isoformat(dt):
    """将datetime转换为ISO格式字符串（兼容旧调用，建议 API 用 format_datetime_for_api）"""
    if dt is None:
        return None
    return dt.isoformat()
