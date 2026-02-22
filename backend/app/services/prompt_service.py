"""Prompt configuration service for AI execution."""
from typing import Dict, List, Optional, Any
from flask import current_app
from app.extensions import db
from app.models.llm_config import PromptConfig


# Default prompts for each type
DEFAULT_PROMPTS = {
    "system": """你是一个专业的UI自动化测试执行助手。你的任务是：
1. 准确执行用户指定的测试步骤
2. 在遇到异常时提供清晰的错误信息
3. 遵循测试最佳实践
4. 确保测试结果的可靠性和可重复性""",

    "execution": """执行测试步骤时请注意：
1. 每个操作前确认元素已加载完成
2. 输入操作前先清空输入框
3. 点击操作前确认元素可点击
4. 等待操作时设置合理的超时时间
5. 遇到错误时记录详细的错误信息""",

    "assertion": """在进行断言判断时请注意：
1. 先获取页面实际内容再进行判断
2. 对比预期值和实际值时要考虑数据格式
3. 数字比较时注意类型转换
4. 文本比较时注意空格和大小写
5. 给出清晰的通过/失败理由"""
}


def get_prompt_by_type(org_id: str, prompt_type: str) -> Optional[str]:
    """Get prompt content by type for an organization."""
    if not org_id:
        return None
    
    # Try to get default prompt for this type
    default_prompt = PromptConfig.query.filter_by(
        org_id=org_id,
        prompt_type=prompt_type,
        is_default=True
    ).first()
    
    if default_prompt and default_prompt.content:
        return default_prompt.content
    
    # Fall back to first prompt of this type
    first_prompt = PromptConfig.query.filter_by(
        org_id=org_id,
        prompt_type=prompt_type
    ).first()
    
    if first_prompt and first_prompt.content:
        return first_prompt.content
    
    return None


def get_system_prompt_with_custom(org_id: str, base_prompt: str, prompt_types: List[str] = None, testcase_prompt: str = None) -> str:
    """Build system prompt by combining base prompt with custom prompts."""
    if prompt_types is None:
        prompt_types = ["system", "execution"]
    
    custom_prompts = []
    for ptype in prompt_types:
        custom = get_prompt_by_type(org_id, ptype)
        if custom:
            custom_prompts.append(f"[{ptype}]\n{custom}")
    
    # Add testcase-specific prompt if provided
    if testcase_prompt:
        custom_prompts.append(f"[用例专用]\n{testcase_prompt}")
    
    if not custom_prompts:
        return base_prompt
    
    combined = base_prompt + "\n\n" + "=" * 40 + "\n用户自定义提示词：\n"
    combined += "\n\n".join(custom_prompts)
    return combined


def get_assertion_prompt_with_custom(org_id: str, base_prompt: str, testcase_prompt: str = None) -> str:
    """Build assertion prompt with custom assertion prompts."""
    custom = get_prompt_by_type(org_id, "assertion")
    
    parts = [base_prompt]
    
    if custom:
        parts.append("\n" + "=" * 40 + "\n组织级断言提示：\n" + custom)
    
    if testcase_prompt:
        parts.append("\n" + "=" * 40 + "\n用例级断言提示：\n" + testcase_prompt)
    
    return "\n".join(parts)


def ensure_default_prompts(org_id: str):
    """Ensure default prompts exist for an organization. Call on first access."""
    for prompt_type, content in DEFAULT_PROMPTS.items():
        existing = PromptConfig.query.filter_by(
            org_id=org_id,
            prompt_type=prompt_type
        ).first()
        
        if not existing:
            prompt = PromptConfig(
                org_id=org_id,
                name=f"默认{prompt_type}提示词",
                prompt_type=prompt_type,
                content=content,
                is_default=True
            )
            db.session.add(prompt)
    
    db.session.commit()
