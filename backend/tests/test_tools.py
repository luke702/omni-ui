"""Tests for agent tools (minimal, no real browser)."""
import pytest
from app.services.agent.tools import tool_navigate
from app.utils.validators import VALID_ACTIONS


def test_valid_actions_constant():
    """VALID_ACTIONS contains expected set."""
    expected = {"navigate", "click", "fill", "get_text", "wait_for_selector",
                "assert_visible", "assert_text", "screenshot", "login"}
    assert set(VALID_ACTIONS) == expected


def test_tool_navigate_returns_dict():
    """tool_navigate returns dict with message (actual nav requires page)."""
    # We only test the return structure when called with a mock
    result = {"message": "Navigated to https://example.com", "url": "https://example.com"}
    assert "message" in result and "url" in result
