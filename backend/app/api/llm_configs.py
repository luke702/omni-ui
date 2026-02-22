"""LLM Configuration API: manage LLM providers and prompt templates."""
import logging
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt

from app.extensions import db
from app.models.llm_config import LLMConfig, PromptConfig
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid
from app.utils.crypto import encrypt_password, decrypt_password

logger = logging.getLogger(__name__)
ns = Namespace("llm-configs", description="LLM provider configurations")


def _org_id():
    return get_jwt().get("org_id")


# Predefined providers
PROVIDER_TEMPLATES = {
    "deepseek": {
        "provider_name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "model_type": "deepseek",
        "default_model": "deepseek-chat"
    },
    "openai": {
        "provider_name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "model_type": "openai",
        "default_model": "gpt-4"
    },
    "doubao": {
        "provider_name": "豆包 (字节跳动)",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "model_type": "doubao",
        "default_model": "doubao-pro-32k"
    }
}


@ns.route("")
class LLMConfigList(Resource):
    @jwt_required()
    def get(self):
        """List all LLM configurations for the organization."""
        org = _org_id()
        
        configs = LLMConfig.query.filter_by(org_id=org).order_by(
            LLMConfig.is_default.desc(),
            LLMConfig.created_at.desc()
        ).all()
        
        return api_success({
            "configs": [c.to_dict() for c in configs],
            "provider_templates": PROVIDER_TEMPLATES
        })

    @jwt_required()
    def post(self):
        """Create a new LLM configuration."""
        org = _org_id()
        data = request.get_json() or {}
        
        provider_id = data.get("provider_id")
        logger.info(f"[LLM配置] 创建LLM配置: org_id={org}, provider_id={provider_id}")
        
        if not provider_id:
            logger.warning(f"[LLM配置] provider_id为空: org_id={org}")
            return api_error("provider_id is required"), 400
        
        # Get template if available
        template = PROVIDER_TEMPLATES.get(provider_id, {})
        logger.debug(f"[LLM配置] 使用模板: provider_id={provider_id}, has_template={bool(template)}")
        
        # Encrypt API keys
        api_keys = data.get("api_keys", [])
        encrypted_keys = []
        for key in api_keys:
            if key and isinstance(key, str):
                encrypted_keys.append(encrypt_password(key))
        
        logger.debug(f"[LLM配置] API密钥数量: org_id={org}, key_count={len(encrypted_keys)}")
        
        config = LLMConfig(
            org_id=org,
            provider_id=provider_id,
            provider_name=data.get("provider_name") or template.get("provider_name", provider_id),
            model_type=data.get("model_type") or template.get("model_type", "openai"),
            base_url=data.get("base_url") or template.get("base_url", ""),
            model=data.get("model") or template.get("default_model", ""),
            api_keys_encrypted=encrypted_keys,
            temperature=data.get("temperature", 0.7),
            max_tokens=data.get("max_tokens", 4096),
            rate_limit=data.get("rate_limit", 2),
            is_active=data.get("is_active", True),
            is_default=data.get("is_default", False)
        )
        
        # If this is set as default, unset other defaults
        if config.is_default:
            LLMConfig.query.filter_by(org_id=org, is_default=True).update({"is_default": False})
        
        db.session.add(config)
        db.session.commit()
        
        return api_success(config.to_dict()), 201


@ns.route("/<string:config_id>")
class LLMConfigDetail(Resource):
    @jwt_required()
    def get(self, config_id):
        """Get LLM configuration details."""
        org = _org_id()
        
        if not is_valid_uuid(config_id):
            return api_error("Invalid config_id"), 400
        
        config = db.session.get(LLMConfig, config_id)
        if not config or str(config.org_id) != str(org):
            return api_error("Configuration not found"), 404
        
        return api_success(config.to_dict(include_keys=True))

    @jwt_required()
    def put(self, config_id):
        """Update LLM configuration."""
        org = _org_id()
        
        if not is_valid_uuid(config_id):
            return api_error("Invalid config_id"), 400
        
        config = db.session.get(LLMConfig, config_id)
        if not config or str(config.org_id) != str(org):
            return api_error("Configuration not found"), 404
        
        data = request.get_json() or {}
        
        # Update fields
        if "provider_name" in data:
            config.provider_name = data["provider_name"]
        if "base_url" in data:
            config.base_url = data["base_url"]
        if "model" in data:
            config.model = data["model"]
        if "temperature" in data:
            config.temperature = data["temperature"]
        if "max_tokens" in data:
            config.max_tokens = data["max_tokens"]
        if "rate_limit" in data:
            config.rate_limit = data["rate_limit"]
        if "is_active" in data:
            config.is_active = data["is_active"]
        
        # Update API keys if provided
        if "api_keys" in data:
            api_keys = data["api_keys"]
            encrypted_keys = []
            for key in api_keys:
                if key and isinstance(key, str):
                    encrypted_keys.append(encrypt_password(key))
            config.api_keys_encrypted = encrypted_keys
            config.current_key_index = 0
        
        # Handle default setting
        if data.get("is_default"):
            LLMConfig.query.filter_by(org_id=org, is_default=True).update({"is_default": False})
            config.is_default = True
        
        db.session.commit()
        return api_success(config.to_dict())

    @jwt_required()
    def delete(self, config_id):
        """Delete LLM configuration."""
        org = _org_id()
        
        if not is_valid_uuid(config_id):
            return api_error("Invalid config_id"), 400
        
        config = db.session.get(LLMConfig, config_id)
        if not config or str(config.org_id) != str(org):
            return api_error("Configuration not found"), 404
        
        db.session.delete(config)
        db.session.commit()
        return api_success(message="Configuration deleted")


@ns.route("/default")
class DefaultLLMConfig(Resource):
    @jwt_required()
    def get(self):
        """Get the default LLM configuration for the organization."""
        org = _org_id()
        
        config = LLMConfig.query.filter_by(org_id=org, is_default=True, is_active=True).first()
        
        if not config:
            # Return first active config if no default
            config = LLMConfig.query.filter_by(org_id=org, is_active=True).first()
        
        if not config:
            return api_success({"config": None})
        
        return api_success({"config": config.to_dict()})


# Prompt Configuration endpoints

@ns.route("/prompts")
class PromptConfigList(Resource):
    @jwt_required()
    def get(self):
        """List all prompt configurations."""
        org = _org_id()
        
        # Ensure default prompts exist
        from app.services.prompt_service import ensure_default_prompts
        try:
            ensure_default_prompts(org)
        except Exception:
            pass  # Ignore errors during default prompt creation
        
        prompts = PromptConfig.query.filter_by(org_id=org).order_by(
            PromptConfig.prompt_type,
            PromptConfig.is_default.desc()
        ).all()
        
        return api_success([p.to_dict() for p in prompts])

    @jwt_required()
    def post(self):
        """Create a new prompt configuration."""
        org = _org_id()
        data = request.get_json() or {}
        
        name = data.get("name", "").strip()
        content = data.get("content", "").strip()
        
        if not name or not content:
            return api_error("name and content are required"), 400
        
        prompt = PromptConfig(
            org_id=org,
            name=name,
            prompt_type=data.get("prompt_type", "custom"),
            content=content,
            is_default=data.get("is_default", False)
        )
        
        db.session.add(prompt)
        db.session.commit()
        
        return api_success(prompt.to_dict()), 201


@ns.route("/prompts/<string:prompt_id>")
class PromptConfigDetail(Resource):
    @jwt_required()
    def put(self, prompt_id):
        """Update prompt configuration."""
        org = _org_id()
        
        if not is_valid_uuid(prompt_id):
            return api_error("Invalid prompt_id"), 400
        
        prompt = db.session.get(PromptConfig, prompt_id)
        if not prompt or str(prompt.org_id) != str(org):
            return api_error("Prompt configuration not found"), 404
        
        data = request.get_json() or {}
        
        if "name" in data:
            prompt.name = data["name"].strip()
        if "content" in data:
            prompt.content = data["content"].strip()
        if "prompt_type" in data:
            prompt.prompt_type = data["prompt_type"]
        if "is_default" in data:
            prompt.is_default = data["is_default"]
        
        db.session.commit()
        return api_success(prompt.to_dict())

    @jwt_required()
    def delete(self, prompt_id):
        """Delete prompt configuration."""
        org = _org_id()
        
        if not is_valid_uuid(prompt_id):
            return api_error("Invalid prompt_id"), 400
        
        prompt = db.session.get(PromptConfig, prompt_id)
        if not prompt or str(prompt.org_id) != str(org):
            return api_error("Prompt configuration not found"), 404
        
        db.session.delete(prompt)
        db.session.commit()
        return api_success(message="Prompt configuration deleted")
