"""项目级 AI 配置：从 project 或 app config 解析 api_key 与 base_url，供 AI 执行与 AI 断言使用。"""
from typing import Any, Optional, Tuple

from flask import current_app


DEFAULT_OPENAI_BASE_URL = "https://api.deepseek.com/v1"


def get_project_ai_config(project: Optional[Any] = None) -> Tuple[str, str]:
    """
    返回 (api_key, base_url)。仅使用项目的 openai_base_url 与 api_key_encrypted；
    项目未配置 API Key 时返回空 key，base_url 未配置时使用默认 DeepSeek 地址。
    """
    api_key = ""
    base_url = DEFAULT_OPENAI_BASE_URL

    if project:
        url = (getattr(project, "openai_base_url", None) or "").strip()
        if url:
            base_url = url
        enc = getattr(project, "api_key_encrypted", None) or ""
        if enc:
            try:
                from app.utils.crypto import decrypt_password
                api_key = decrypt_password(enc)
            except Exception:
                pass

    return api_key, base_url
