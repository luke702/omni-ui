"""Playwright tool functions used by both rule engine and agent. All accept page (no global page)."""
from typing import Any, Optional

# Page is playwright.sync_api.Page; we use Any to avoid import in type hint
def tool_navigate(page: Any, value: str, **kwargs: Any) -> dict:
    """Navigate to URL. value is the URL."""
    page.goto(value, timeout=30000)
    return {"message": f"Navigated to {value}", "url": value}


def tool_click(page: Any, selector: str, **kwargs: Any) -> dict:
    """Click element by selector."""
    page.click(selector, timeout=10000)
    return {"message": f"Clicked {selector}"}


def tool_fill(page: Any, selector: str, value: str = "", **kwargs: Any) -> dict:
    """Fill input by selector with value."""
    page.fill(selector, value or "", timeout=10000)
    return {"message": f"Filled {selector}"}


def tool_get_text(page: Any, selector: str, **kwargs: Any) -> dict:
    """Get text content of element."""
    text = page.locator(selector).first.text_content(timeout=10000) or ""
    return {"message": "Got text", "text": text}


def tool_wait_for_selector(page: Any, selector: str, **kwargs: Any) -> dict:
    """Wait for selector to be visible."""
    page.wait_for_selector(selector, state="visible", timeout=15000)
    return {"message": f"Waited for {selector}"}


def tool_assert_visible(page: Any, selector: str, **kwargs: Any) -> dict:
    """Assert element is visible."""
    page.wait_for_selector(selector, state="visible", timeout=10000)
    return {"message": f"Assert visible: {selector}"}


def _get_text_by_scope(
    page: Any,
    selector: str,
    scope: str = "element",
    scope_nodes: int = 10,
) -> str:
    """
    按范围获取用于断言检查的文本。
    scope: element=仅当前元素, nearby=当前元素+附近最多 scope_nodes 个节点, dom=整页 body
    """
    locator = page.locator(selector).first
    locator.wait_for(state="visible", timeout=10000)
    if scope == "dom" or scope == "all":
        # 全部 DOM：用 text_content 取整页文本（含不可见节点），避免遗漏动态或隐藏内容
        return (page.locator("body").text_content(timeout=5000) or "")[:20000]
    if scope == "element":
        return locator.text_content() or ""
    # nearby: 当前元素 + 前序兄弟 + 后序兄弟 + 父节点，最多 scope_nodes 个节点的文本
    try:
        handle = locator.element_handle()
        if not handle:
            return locator.text_content() or ""
        max_nodes = max(1, min(int(scope_nodes), 50))
        text = page.evaluate(
            """([el, maxNodes]) => {
                if (!el) return '';
                const nodes = [el];
                let p = el.previousElementSibling;
                while (p && nodes.length < maxNodes) { nodes.unshift(p); p = p.previousElementSibling; }
                p = el.nextElementSibling;
                while (p && nodes.length < maxNodes) { nodes.push(p); p = p.nextElementSibling; }
                if (nodes.length < maxNodes && el.parentElement) nodes.push(el.parentElement);
                return nodes.slice(0, maxNodes).map(n => (n.textContent || '').trim()).filter(Boolean).join(' ');
            }""",
            [handle, max_nodes],
        )
        return text or ""
    except Exception:
        return locator.text_content() or ""


def tool_assert_text(
    page: Any,
    selector: str,
    value: Optional[str] = None,
    assertion_scope: str = "nearby",
    assertion_scope_nodes: int = 10,
    **kwargs: Any,
) -> dict:
    """
    断言指定范围内文本包含预期内容。
    assertion_scope: element=仅当前元素, nearby=附近最多 N 节点(默认10), dom=全部DOM
    assertion_scope_nodes: 当 scope 为 nearby 时的最大节点数，默认 10
    """
    expected = value or (kwargs.get("assertion") or "")
    scope = str(kwargs.get("assertion_scope") or assertion_scope or "nearby").strip().lower()
    if scope not in ("element", "nearby", "dom", "all"):
        scope = "nearby"
    try:
        scope_nodes = int(kwargs.get("assertion_scope_nodes") or assertion_scope_nodes or 10)
        scope_nodes = max(1, min(scope_nodes, 50))
    except (TypeError, ValueError):
        scope_nodes = 10
    actual = _get_text_by_scope(page, selector, scope=scope, scope_nodes=scope_nodes)
    if expected and expected not in actual:
        scope_desc = f"scope={scope}" + (f", nodes={scope_nodes}" if scope == "nearby" else "")
        raise AssertionError(f"Expected text '{expected}' not found in {scope_desc}: '{actual[:300]}{'…' if len(actual) > 300 else ''}'")
    return {"message": f"Assert text: {selector} (scope={scope})", "actual": actual}


def tool_screenshot(page: Any, **kwargs: Any) -> dict:
    """Take screenshot. Returns bytes in 'screenshot_bytes' for caller to persist."""
    # 不传 path 时 Playwright 返回 bytes
    screenshot_bytes = page.screenshot()
    return {"message": "Screenshot taken", "screenshot_bytes": screenshot_bytes}


def tool_login(page: Any, project: Any, **kwargs: Any) -> dict:
    """Navigate to project login URL (or project URL). No credentials/selectors."""
    if not project:
        raise ValueError("Project required for login")
    login_url = getattr(project, "login_url", None) or getattr(project, "url", None)
    if not login_url:
        return {"message": "No login URL configured"}
    page.goto(login_url, timeout=15000)
    return {"message": "Navigated to login URL"}
