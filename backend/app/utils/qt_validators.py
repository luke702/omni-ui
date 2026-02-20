"""Qt step validation: action + selector_qt."""
from typing import Any

QT_VALID_ACTIONS = {
    "navigate", "click", "fill", "get_text", "wait_for_selector",
    "assert_visible", "assert_text", "assert_window_title", "assert_pixel_color",
    "assert_hidden", "assert_enabled", "assert_window_exists",
    "screenshot",
}


def validate_qt_step(step: Any) -> tuple[bool, str]:
    """Validate a single Qt step. Returns (ok, error_message)."""
    if not isinstance(step, dict):
        return False, "step must be a dict"
    action = step.get("action")
    if action not in QT_VALID_ACTIONS:
        return False, f"invalid action: {action}"
    
    # 需要选择器的动作
    selector_actions = ("click", "fill", "get_text", "wait_for_selector", 
                        "assert_visible", "assert_text", "assert_pixel_color",
                        "assert_hidden", "assert_enabled")
    if action in selector_actions:
        sel = step.get("selector_qt")
        if not sel or not isinstance(sel, dict):
            return False, "selector_qt required for this action"
        if not sel.get("strategy") or not sel.get("value"):
            return False, "selector_qt.strategy and selector_qt.value required"
    
    # fill动作需要value
    if action == "fill":
        if "value" not in step:
            pass  # 允许空值
    
    # 文本断言需要预期文本
    if action == "assert_text":
        if not step.get("value") and not step.get("assertion"):
            return False, "assert_text requires value or assertion (expected text)"
    
    # 窗口标题断言需要预期标题
    if action == "assert_window_title":
        if not step.get("value"):
            return False, "assert_window_title requires value (expected title)"
    
    # 像素颜色断言需要颜色值
    if action == "assert_pixel_color":
        if not step.get("expected_color"):
            return False, "assert_pixel_color requires expected_color"
    
    return True, ""


def validate_qt_steps(steps: Any) -> tuple[bool, str]:
    """Validate steps list. Returns (ok, error_message)."""
    if not isinstance(steps, list):
        return False, "steps must be a list"
    for i, step in enumerate(steps):
        ok, msg = validate_qt_step(step)
        if not ok:
            return False, f"step {i}: {msg}"
    return True, ""
