"""时间工具函数 - 使用本地时区时间"""
from datetime import datetime
import time


def get_local_now():
    """获取当前本地时间（替代datetime.utcnow()）"""
    return datetime.now()  # Python的datetime.now()默认使用本地时区


def to_isoformat(dt):
    """将datetime转换为ISO格式字符串"""
    if dt is None:
        return None
    return dt.isoformat()
