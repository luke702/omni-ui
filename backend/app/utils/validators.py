"""Request validators: UUID, URL, step JSON schema."""
import re
from typing import Any

VALID_ACTIONS = {
    "navigate", "click", "fill", "get_text", "wait_for_selector",
    "assert_visible", "assert_text", "screenshot", "login",
    "ai_action", "wait",  # AI-executable action and wait action
}


def is_valid_uuid(value: str) -> bool:
    """Check if string is valid UUID."""
    if not value:
        return False
    uuid_re = re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
        re.I,
    )
    return bool(uuid_re.match(value))


def is_valid_url(value: str) -> bool:
    """Check if string is valid URL."""
    if not value:
        return False
    return value.startswith("http://") or value.startswith("https://")


def validate_step(step: Any) -> tuple[bool, str]:
    """
    Validate a single step dict. Returns (ok, error_message).
    """
    if not isinstance(step, dict):
        return False, "step must be a dict"
    action = step.get("action")
    if action not in VALID_ACTIONS:
        return False, f"invalid action: {action}"
    # ai_action, wait, navigate, screenshot, login don't require selector
    no_selector_required = {"ai_action", "wait", "navigate", "screenshot", "login"}
    if action in ("click", "fill", "get_text", "wait_for_selector", "assert_visible", "assert_text"):
        if "selector" not in step or step.get("selector") is None:
            return False, "selector required for this action"
    if action == "fill":
        if "value" not in step:
            return False, "value required for fill"
    return True, ""


def validate_steps(steps: Any) -> tuple[bool, str]:
    """Validate steps list. Returns (ok, error_message)."""
    if not isinstance(steps, list):
        return False, "steps must be a list"
    for i, step in enumerate(steps):
        ok, msg = validate_step(step)
        if not ok:
            return False, f"step {i}: {msg}"
    return True, ""
