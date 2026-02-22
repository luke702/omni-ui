"""Agent builder: single tool call per step using DeepSeek."""
from typing import Any, Dict, Optional

# Lazy imports inside functions to avoid loading langchain at app startup when not needed.


def agent_execute_step(step: Dict[str, Any], page: Any, project: Optional[Any] = None, testcase: Optional[Any] = None) -> Dict[str, Any]:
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
        "remark": step.get("remark"),
        "ai_instruction": step.get("ai_instruction"),
        "url": step.get("url"),  # For navigate action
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

    from app.utils.ai_config import get_project_ai_config, get_project_ai_config_full
    api_key, base_url, extra_config = get_project_ai_config_full(project)
    if not api_key:
        return rule_run(normalized, page, project=project)
    
    # Get model from config or use default
    model = extra_config.get("model", "deepseek-chat") if extra_config else "deepseek-chat"

    llm = ChatOpenAI(
        model=model,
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

    # Base system prompt
    base_system_prompt = "You are a browser automation assistant. Execute exactly one tool call for the user request."
    
    # Get custom prompts from organization and testcase
    org_id = str(getattr(project, 'org_id', '')) if project else None
    testcase_prompt = getattr(testcase, 'prompt_config', None) if testcase else None
    
    if org_id:
        try:
            from app.services.prompt_service import get_system_prompt_with_custom, ensure_default_prompts
            ensure_default_prompts(org_id)
            system_prompt = get_system_prompt_with_custom(org_id, base_system_prompt, testcase_prompt=testcase_prompt)
        except Exception as e:
            current_app.logger.warning("Failed to load custom prompts: %s", e)
            system_prompt = base_system_prompt
    else:
        system_prompt = base_system_prompt
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])
    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools, max_iterations=1, handle_parsing_errors=True)
    desc = step_to_description(step)
    out = executor.invoke({"input": desc})
    return {"message": out.get("output", "Agent completed")}
