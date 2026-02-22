"""LLM Configuration Service: Manages multi-provider LLM configs with API key rotation."""
import time
import threading
from typing import Any, Dict, List, Optional, Tuple
from flask import current_app
from app.extensions import db
from app.models.llm_config import LLMConfig
from app.utils.crypto import decrypt_password


class LLMService:
    """Service for managing LLM configurations with multi-key rotation."""

    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._request_counters = {}
                    cls._instance._last_request_time = {}
        return cls._instance

    def get_llm_config(self, org_id: str, config_id: Optional[str] = None) -> Optional[LLMConfig]:
        """
        Get LLM config by ID or return the default for the organization.
        
        Args:
            org_id: Organization ID
            config_id: Optional specific config ID
            
        Returns:
            LLMConfig instance or None
        """
        query = LLMConfig.query.filter_by(org_id=org_id, is_active=True)
        
        if config_id:
            return query.filter_by(id=config_id).first()
        
        # Return default config for org
        default_config = query.filter_by(is_default=True).first()
        if default_config:
            return default_config
        
        # Fall back to first active config
        return query.first()

    def get_available_configs(self, org_id: str) -> List[LLMConfig]:
        """Get all active LLM configs for an organization."""
        return LLMConfig.query.filter_by(org_id=org_id, is_active=True).all()

    def get_next_api_key(self, config: LLMConfig) -> Tuple[str, Dict[str, Any]]:
        """
        Get the next available API key using round-robin with rate limiting.
        
        Args:
            config: LLMConfig instance
            
        Returns:
            Tuple of (api_key, metadata) where metadata contains rate limit info
        """
        if not config.api_keys_encrypted:
            return "", {}
        
        provider_key = f"{config.id}"
        current_time = time.time()
        
        # Check rate limit
        last_request = self._last_request_time.get(provider_key, 0)
        request_count = self._request_counters.get(provider_key, 0)
        
        # Reset counter if more than 1 second has passed
        if current_time - last_request > 1:
            self._request_counters[provider_key] = 0
            request_count = 0
        
        # Check if rate limited
        if request_count >= config.rate_limit:
            # Wait for rate limit window
            wait_time = 1 - (current_time - last_request)
            if wait_time > 0:
                time.sleep(wait_time)
            self._request_counters[provider_key] = 0
        
        # Get current key index
        key_index = config.current_key_index % len(config.api_keys_encrypted)
        encrypted_key = config.api_keys_encrypted[key_index]
        
        try:
            api_key = decrypt_password(encrypted_key)
        except Exception:
            api_key = ""
        
        # Update counters
        self._request_counters[provider_key] = self._request_counters.get(provider_key, 0) + 1
        self._last_request_time[provider_key] = time.time()
        
        # Update key index in database (rotate)
        new_index = (key_index + 1) % len(config.api_keys_encrypted)
        if new_index != config.current_key_index:
            config.current_key_index = new_index
            db.session.commit()
        
        metadata = {
            "provider_id": config.provider_id,
            "provider_name": config.provider_name,
            "model": config.model,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "key_index": key_index
        }
        
        return api_key, metadata

    def get_llm_client_config(self, config: LLMConfig) -> Dict[str, Any]:
        """
        Get full client configuration for LLM calls.
        
        Args:
            config: LLMConfig instance
            
        Returns:
            Dict with api_key, base_url, model, temperature, max_tokens
        """
        api_key, metadata = self.get_next_api_key(config)
        
        return {
            "api_key": api_key,
            "base_url": config.base_url,
            "model": config.model,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "provider_id": config.provider_id,
            "provider_name": config.provider_name
        }


# Singleton instance
llm_service = LLMService()


def get_llm_config_for_project(project: Any) -> Tuple[str, str, Dict[str, Any]]:
    """
    Get LLM configuration for a project.
    
    Priority:
    1. Project's associated llm_config
    2. Organization's default llm_config
    3. Project's legacy openai_base_url and api_key_encrypted
    4. Environment variables
    
    Args:
        project: Project or QtProject instance
        
    Returns:
        Tuple of (api_key, base_url, extra_config)
    """
    from app.utils.crypto import decrypt_password
    
    extra_config = {}
    
    # Default values
    default_base_url = current_app.config.get("OPENAI_BASE_URL", "https://api.deepseek.com/v1")
    env_api_key = current_app.config.get("OPENAI_API_KEY", "")
    
    # Try to get LLM config from project's llm_config_id
    llm_config_id = getattr(project, "llm_config_id", None)
    org_id = getattr(project, "org_id", None)
    
    if llm_config_id and org_id:
        config = llm_service.get_llm_config(org_id, str(llm_config_id))
        if config:
            client_config = llm_service.get_llm_client_config(config)
            return (
                client_config["api_key"],
                client_config["base_url"],
                {
                    "model": client_config["model"],
                    "temperature": client_config["temperature"],
                    "max_tokens": client_config["max_tokens"],
                    "provider_id": client_config["provider_id"],
                    "provider_name": client_config["provider_name"]
                }
            )
    
    # Try organization's default LLM config
    if org_id:
        config = llm_service.get_llm_config(org_id)
        if config:
            client_config = llm_service.get_llm_client_config(config)
            return (
                client_config["api_key"],
                client_config["base_url"],
                {
                    "model": client_config["model"],
                    "temperature": client_config["temperature"],
                    "max_tokens": client_config["max_tokens"],
                    "provider_id": client_config["provider_id"],
                    "provider_name": client_config["provider_name"]
                }
            )
    
    # Fall back to project's legacy config
    base_url = getattr(project, "openai_base_url", None) or default_base_url
    
    # Handle different attribute names for api_key
    api_key_encrypted = None
    if hasattr(project, "api_key_encrypted"):
        api_key_encrypted = project.api_key_encrypted
    elif hasattr(project, "_api_key"):
        api_key_encrypted = project._api_key
    
    if api_key_encrypted:
        try:
            api_key = decrypt_password(api_key_encrypted)
        except Exception:
            api_key = env_api_key
    else:
        api_key = env_api_key
    
    return api_key, base_url, extra_config
