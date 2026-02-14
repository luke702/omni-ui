"""Agent builder: single tool call per step using DeepSeek."""
from typing import Any, Dict, Optional

# Lazy imports inside functions to avoid loading langchain at app startup when not needed.


def agent_execute_step(step: Dict[str, Any], page: Any, project: Optional[Any] = None) -> Dict[str, Any]:
    """
    Execute one step via LLM agent when rule engine cannot. Returns result dict.
    Uses LangChain create_tool_calling_agent with single tool call.
    """
    from app.services.agent.prompt import step_to_description
    from app.services.step_mapper import execute_by_rule
    from flask import current_app

    # Fallback: if we have enough fields, try rule engine again with normalized step
    from app.services.step_mapper import can_execute_by_rules, execute_by_rule as rule_run
    normalized = {
        "action": step.get("action"),
        "selector": step.get("selector"),
        "value": step.get("value"),
        "assertion": step.get("assertion"),
        "ai_assertion": step.get("ai_assertion"),
    }
    if can_execute_by_rules(normalized):
        return rule_run(normalized, page, project=project)

    try:
        from langchain_openai import ChatOpenAI
        from langchain.agents import create_tool_calling_agent, AgentExecutor
        from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
        from langchain_core.tools import tool
    except ImportError:
        current_app.logger.warning("LangChain not available, falling back to rule engine")
        return rule_run(normalized, page, project=project)

    api_key = current_app.config.get("DEEPSEEK_API_KEY")
    base_url = current_app.config.get("OPENAI_BASE_URL")
    if not api_key:
        return rule_run(normalized, page, project=project)

    llm = ChatOpenAI(
        model="deepseek-chat",
        openai_api_key=api_key,
        openai_api_base=base_url,
        temperature=0,
    )

    # Build tools that delegate to our Playwright tools (pass page/project via closure)
    @tool
    def navigate(value: str) -> str:
        from app.services.agent.tools import tool_navigate
        r = tool_navigate(page, value=value)
        return r.get("message", "ok")

    @tool
    def click(selector: str) -> str:
        from app.services.agent.tools import tool_click
        r = tool_click(page, selector=selector)
        return r.get("message", "ok")

    @tool
    def fill(selector: str, value: str = "") -> str:
        from app.services.agent.tools import tool_fill
        r = tool_fill(page, selector=selector, value=value)
        return r.get("message", "ok")

    @tool
    def get_text(selector: str) -> str:
        from app.services.agent.tools import tool_get_text
        r = tool_get_text(page, selector=selector)
        return r.get("text", r.get("message", ""))

    @tool
    def wait_for_selector(selector: str) -> str:
        from app.services.agent.tools import tool_wait_for_selector
        r = tool_wait_for_selector(page, selector=selector)
        return r.get("message", "ok")

    @tool
    def assert_visible(selector: str) -> str:
        from app.services.agent.tools import tool_assert_visible
        r = tool_assert_visible(page, selector=selector)
        return r.get("message", "ok")

    @tool
    def assert_text(selector: str, expected: str) -> str:
        from app.services.agent.tools import tool_assert_text
        r = tool_assert_text(page, selector=selector, value=expected)
        return r.get("message", "ok")

    @tool
    def screenshot() -> str:
        from app.services.agent.tools import tool_screenshot
        r = tool_screenshot(page)
        return r.get("message", "ok")

    tools = [navigate, click, fill, get_text, wait_for_selector, assert_visible, assert_text, screenshot]
    if project:
        @tool
        def login() -> str:
            from app.services.agent.tools import tool_login
            r = tool_login(page, project=project)
            return r.get("message", "ok")
        tools.append(login)

    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a browser automation assistant. Execute exactly one tool call for the user request."),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])
    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools, max_iterations=1, handle_parsing_errors=True)
    desc = step_to_description(step)
    out = executor.invoke({"input": desc})
    return {"message": out.get("output", "Agent completed")}
