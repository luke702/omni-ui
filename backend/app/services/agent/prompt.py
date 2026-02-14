"""Prompt for agent: step to natural language."""
from typing import Dict, Any


def step_to_description(step: Dict[str, Any]) -> str:
    """Convert step dict to natural language for LLM."""
    action = step.get("action", "")
    selector = step.get("selector") or ""
    value = step.get("value") or ""
    assertion = step.get("assertion") or ""
    ai_assertion = step.get("ai_assertion") or ""
    remark = step.get("remark") or ""
    parts = [f"Action: {action}"]
    if selector:
        parts.append(f"Selector: {selector}")
    if value:
        parts.append(f"Value: {value}")
    if assertion:
        parts.append(f"Assertion (traditional): {assertion}")
    if ai_assertion:
        parts.append(f"AI Assertion: {ai_assertion}")
    if remark:
        parts.append(f"Remark: {remark}")
    return ". ".join(parts)
