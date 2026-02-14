"""Tests for step_mapper."""
import pytest
from app.services.step_mapper import can_execute_by_rules
from app.utils.validators import VALID_ACTIONS


@pytest.mark.parametrize("action", list(VALID_ACTIONS))
def test_valid_actions_navigate(action):
    """Navigate does not require selector."""
    step = {"action": "navigate", "selector": None, "value": "https://example.com", "assertion": None, "ai_assertion": None}
    if action == "navigate":
        assert can_execute_by_rules(step) is True


def test_click_requires_selector():
    """Click requires selector."""
    assert can_execute_by_rules({"action": "click", "selector": "#btn"}) is True
    assert can_execute_by_rules({"action": "click", "selector": None}) is False


def test_fill_requires_value_key():
    """Fill requires 'value' in step."""
    assert can_execute_by_rules({"action": "fill", "selector": "#input", "value": "x"}) is True
    assert can_execute_by_rules({"action": "fill", "selector": "#input"}) is False


def test_invalid_action():
    """Invalid action returns False."""
    assert can_execute_by_rules({"action": "invalid"}) is False
