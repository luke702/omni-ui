"""项目级 AI 配置：从 LLM 配置表、project 或 app config 解析 api_key 与 base_url，供 AI 执行与 AI 断言使用。"""
from typing import Any, Dict, Optional, Tuple

from flask import current_app


DEFAULT_OPENAI_BASE_URL = "https://api.deepseek.com/v1"


def get_project_ai_config(project: Optional[Any] = None) -> Tuple[str, str]:
    """
    返回 (api_key, base_url)。优先级：
    1. 项目关联的 llm_config
    2. 组织默认的 llm_config
    3. 项目的 openai_base_url 与 api_key_encrypted（兼容旧配置）
    4. 环境变量
    
    项目未配置 API Key 时返回空 key，base_url 未配置时使用默认 DeepSeek 地址。
    """
    from app.services.llm_service import get_llm_config_for_project
    
    if project:
        # Try new LLM config system first
        try:
            api_key, base_url, extra = get_llm_config_for_project(project)
            if api_key:
                return api_key, base_url
        except Exception:
            pass  # Fall back to legacy config
        
        # Legacy project-level config
        url = (getattr(project, "openai_base_url", None) or "").strip()
        base_url = url if url else DEFAULT_OPENAI_BASE_URL
        
        enc = getattr(project, "api_key_encrypted", None) or getattr(project, "_api_key", None) or ""
        if enc:
            try:
                from app.utils.crypto import decrypt_password
                api_key = decrypt_password(enc)
                if api_key:
                    return api_key, base_url
            except Exception:
                pass
    
    # Fall back to environment variables
    api_key = current_app.config.get("OPENAI_API_KEY", "")
    base_url = current_app.config.get("OPENAI_BASE_URL", DEFAULT_OPENAI_BASE_URL)
    
    return api_key, base_url


def get_project_ai_config_full(project: Optional[Any] = None) -> Tuple[str, str, Dict[str, Any]]:
    """
    返回完整的 AI 配置 (api_key, base_url, extra_config)。
    extra_config 包含: model, temperature, max_tokens, provider_id, provider_name
    
    用于需要更精细控制的场景。
    """
    from app.services.llm_service import get_llm_config_for_project
    
    if project:
        try:
            return get_llm_config_for_project(project)
        except Exception:
            pass
    
    # Fall back to basic config
    api_key, base_url = get_project_ai_config(project)
    return api_key, base_url, {}
