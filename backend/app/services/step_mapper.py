"""Step rule engine: can_execute_by_rules and execute_by_rule."""
import logging
from typing import Any, Optional

from app.utils.validators import VALID_ACTIONS

logger = logging.getLogger(__name__)


def can_execute_by_rules(step: dict) -> bool:
    """Determine if step can be executed by rule engine (no LLM)."""
    action = step.get("action")
    if action not in VALID_ACTIONS:
        return False
    # ai_action requires AI execution
    if action == "ai_action":
        return False
    if action in ("click", "fill", "get_text", "wait_for_selector", "assert_visible", "assert_text"):
        if not step.get("selector"):
            return False
    if action == "fill":
        return "value" in step  # value can be empty string
    if action == "login":
        # login is executable only when project is provided (in executor)
        return True
    return True


def normalize_step(step: dict) -> dict:
    """标准化步骤（含断言范围），供 executor 与 execute_by_rule 统一使用。"""
    return _normalize_step(step)


def _normalize_step(step: dict) -> dict:
    """Ensure step has action, selector, value, assertion, assertion_scope, assertion_scope_nodes, ai_assertion, remark, ai_instruction."""
    raw_scope = step.get("assertion_scope")
    scope = (str(raw_scope).strip().lower() if raw_scope is not None and raw_scope != "" else "nearby")
    if scope not in ("element", "nearby", "dom", "all"):
        scope = "nearby"
    try:
        scope_nodes = int(step.get("assertion_scope_nodes") or 10)
        scope_nodes = max(1, min(scope_nodes, 50))
    except (TypeError, ValueError):
        scope_nodes = 10
    
    # Value can come from 'value' or 'url' field
    value = step.get("value") if "value" in step else step.get("url")
    
    return {
        "action": step.get("action"),
        "selector": step.get("selector") if "selector" in step else None,
        "value": value,
        "assertion": step.get("assertion") if "assertion" in step else None,
        "assertion_scope": scope,
        "assertion_scope_nodes": scope_nodes,
        "ai_assertion": step.get("ai_assertion") if "ai_assertion" in step else None,
        "remark": step.get("remark") if "remark" in step else None,
        "ai_instruction": step.get("ai_instruction") if "ai_instruction" in step else None,
        "wait_ms": step.get("wait_ms") if "wait_ms" in step else None,
    }


def execute_by_rule(
    step: dict,
    page: Any,
    project: Optional[Any] = None,
    execution_id: Optional[str] = None,
    step_seq: Optional[int] = None,
    screenshot_store: Optional[Any] = None,
) -> dict:
    """
    Execute a single step via rule engine. Returns dict with message, screenshot_url (if any).
    """
    from app.services.agent import tools as agent_tools

    s = _normalize_step(step)
    action = s["action"]
    selector = s.get("selector")
    value = s.get("value")
    assertion = s.get("assertion")
    
    logger.debug(f"[步骤映射] 规则执行步骤: execution_id={execution_id}, step={step_seq}, action={action}, selector={selector[:50] if selector else 'None'}")

    result: dict = {}
    if action == "navigate":
        logger.debug(f"[步骤映射] 导航: url={value[:80] if value else 'None'}")
        result = agent_tools.tool_navigate(page, value=value or "")
    elif action == "click":
        logger.debug(f"[步骤映射] 点击: selector={selector}")
        result = agent_tools.tool_click(page, selector=selector or "")
    elif action == "fill":
        # 支持录制扩展的密码占位符：不在 steps 中保存明文，执行时用项目配置解密填充
        real_value = value or ""
        if project and real_value == "__PASSWORD__":
            try:
                from app.utils.crypto import decrypt_password
                real_value = decrypt_password(getattr(project, "password_encrypted", "") or "")
                logger.debug(f"[步骤映射] 填充(使用项目密码): selector={selector}")
            except Exception:
                real_value = ""
                logger.warning(f"[步骤映射] 密码解密失败: selector={selector}")
        else:
            logger.debug(f"[步骤映射] 填充: selector={selector}, value_len={len(real_value)}")
        result = agent_tools.tool_fill(page, selector=selector or "", value=real_value)
    elif action == "get_text":
        logger.debug(f"[步骤映射] 获取文本: selector={selector}")
        result = agent_tools.tool_get_text(page, selector=selector or "")
    elif action == "wait_for_selector":
        logger.debug(f"[步骤映射] 等待元素: selector={selector}")
        result = agent_tools.tool_wait_for_selector(page, selector=selector or "")
    elif action == "assert_visible":
        logger.debug(f"[步骤映射] 断言可见: selector={selector}")
        result = agent_tools.tool_assert_visible(page, selector=selector or "")
    elif action == "assert_text":
        # 断言文本：预期内容取自 assertion，范围由 assertion_scope / assertion_scope_nodes 控制
        logger.debug(f"[步骤映射] 断言文本: selector={selector}, scope={s.get('assertion_scope')}")
        result = agent_tools.tool_assert_text(
            page,
            selector=selector or "",
            value=assertion or value,
            assertion_scope=s.get("assertion_scope") or "nearby",
            assertion_scope_nodes=s.get("assertion_scope_nodes", 10),
        )
    elif action == "screenshot":
        logger.debug(f"[步骤映射] 截图: step={step_seq}")
        result = agent_tools.tool_screenshot(page)
        if screenshot_store and execution_id is not None and step_seq is not None:
            buf = result.get("screenshot_bytes")
            if buf:
                url = screenshot_store.save(execution_id, buf, step_seq)
                result["screenshot_url"] = url
                result.pop("screenshot_bytes", None)
                logger.debug(f"[步骤映射] 截图已保存: url={url}")
    elif action == "login":
        logger.debug(f"[步骤映射] 自动登录: project={project.name if project else 'None'}")
        result = agent_tools.tool_login(page, project=project)
    elif action == "wait":
        # Wait action - pause execution
        import time
        wait_ms = s.get("wait_ms") or 1000
        try:
            wait_ms = int(wait_ms)
        except (TypeError, ValueError):
            wait_ms = 1000
        wait_ms = max(100, min(wait_ms, 30000))  # Limit: 100ms to 30s
        logger.debug(f"[步骤映射] 等待: wait_ms={wait_ms}")
        time.sleep(wait_ms / 1000.0)
        result = {"message": f"等待 {wait_ms}ms"}
    elif action == "ai_action":
        # AI action - return special marker to trigger AI execution
        # The executor should handle this by calling agent_execute_step
        ai_instruction = s.get("ai_instruction") or s.get("remark") or ""
        logger.info(f"[步骤映射] AI操作指令: instruction={ai_instruction[:80] if ai_instruction else 'None'}")
        result = {
            "message": "需要AI执行",
            "requires_ai": True,
            "ai_instruction": ai_instruction,
        }

    return result
