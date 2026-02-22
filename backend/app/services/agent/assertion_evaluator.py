"""AI 断言评估：根据自然语言断言描述，用 Agent + tools 得到通过/不通过结论，并返回执行过程日志。"""
from typing import Any, Dict, List, Optional

from app.services.agent.assertion_refs import (
    build_assertion_with_refs,
    fetch_api_content,
    fetch_txt_content,
    fetch_markdown_content,
    fetch_docs_content,
    fetch_pdf_content,
)


def _truncate(s: str, max_len: int = 600) -> str:
    if not s:
        return ""
    s = (s or "").strip()
    return (s[:max_len] + "…") if len(s) > max_len else s


def run_assertion_evaluation(
    page: Any,
    assertion_text: str,
    project: Optional[Any] = None,
    testcase: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    用 LLM Agent 评估当前页面是否满足断言描述。必须通过 assert_success 或 assert_failure 得到结论。
    返回 {"passed": bool, "message": str, "logs": [{"level", "tool", "message", "detail"}]}，logs 按执行顺序。
    """
    from flask import current_app

    result_holder = {"passed": False, "message": ""}
    eval_logs: List[Dict[str, Any]] = []

    try:
        from langchain_openai import ChatOpenAI
        from langchain.agents import create_agent
        from langchain_core.tools import tool
        from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
    except ImportError as e:
        current_app.logger.warning("LangChain not available for assertion evaluation: %s", e)
        return {"passed": False, "message": "LangChain 未安装，无法进行 AI 断言评估。请执行: pip install langchain langchain-core langchain-openai", "logs": []}

    from app.utils.ai_config import get_project_ai_config, get_project_ai_config_full
    api_key, base_url, extra_config = get_project_ai_config_full(project)
    if not api_key:
        return {"passed": False, "message": "未配置项目 AI API Key（请在项目中配置 AI 地址与 API Key）", "logs": []}
    
    # Get model from config or use default
    model = extra_config.get("model", "deepseek-chat") if extra_config else "deepseek-chat"

    try:
        # 解析断言文本中的 @api、@txt、@markdown、@docs、@pdf，拉取内容并注入上下文
        try:
            assertion_for_agent = build_assertion_with_refs(assertion_text, project)
        except Exception as ref_err:
            current_app.logger.warning("AI 断言 @ 引用解析失败，将使用原文: %s", ref_err)
            assertion_for_agent = assertion_text
        has_refs = assertion_for_agent != assertion_text
        eval_logs.append({
            "level": "INFO",
            "tool": "ai_assert_start",
            "message": f"开始 AI 断言评估，断言描述：{_truncate(assertion_text, 200)}" + ("（已解析 @ 引用并注入参考资料）" if has_refs else ""),
            "detail": None,
        })

        @tool
        def get_page_text() -> str:
            """获取当前页面主体可见文本，用于判断页面内容是否满足断言。"""
            try:
                text = page.locator("body").inner_text(timeout=5000) or ""
                return (text[:8000] + "...") if len(text) > 8000 else text
            except Exception as e:
                return f"[获取页面文本失败: {e}]"

        @tool
        def get_api_doc() -> str:
            """获取项目配置的 API 文档内容（若有）。若未配置则返回提示。"""
            if project and getattr(project, "api_doc_url", None):
                try:
                    import urllib.request
                    with urllib.request.urlopen(getattr(project, "api_doc_url"), timeout=5) as r:
                        return (r.read().decode("utf-8", errors="ignore"))[:6000]
                except Exception as e:
                    return f"[获取 API 文档失败: {e}]"
            return "当前未配置 API 文档（项目 api_doc_url）。可根据页面文本判断。"

        @tool
        def api_request(path_or_url: str) -> str:
            """请求接口：GET 路径或完整 URL，返回响应内容。相对路径时使用项目 base URL。断言中需对比接口数据时可调用。"""
            return fetch_api_content(path_or_url, project)

        @tool
        def read_txt(path_or_url: str) -> str:
            """获取指定 URL 或路径的纯文本内容。相对路径时使用项目 base URL。"""
            return fetch_txt_content(path_or_url, project)

        @tool
        def read_markdown(path_or_url: str) -> str:
            """获取指定 URL 的 Markdown/文本内容。"""
            return fetch_markdown_content(path_or_url, project)

        @tool
        def read_docs(path_or_url: str) -> str:
            """获取指定 URL 的 Word 文档(.docx)文本内容。"""
            return fetch_docs_content(path_or_url, project)

        @tool
        def read_pdf(path_or_url: str) -> str:
            """获取指定 URL 的 PDF 文本内容。"""
            return fetch_pdf_content(path_or_url, project)

        @tool
        def assert_success(reason: str) -> str:
            """当你认为当前页面满足断言时调用，传入简短理由。调用后评估结束。"""
            result_holder["passed"] = True
            result_holder["message"] = reason or "通过"
            return "已记录为通过"

        @tool
        def assert_failure(reason: str) -> str:
            """当你认为当前页面不满足断言时调用，传入简短理由。调用后评估结束。"""
            result_holder["passed"] = False
            result_holder["message"] = reason or "未通过"
            return "已记录为未通过"

        tools = [
            get_page_text,
            get_api_doc,
            api_request,
            read_txt,
            read_markdown,
            read_docs,
            read_pdf,
            assert_success,
            assert_failure,
        ]
        base_system_prompt = (
            "你是一个自动化测试断言评估助手。根据用户给出的断言描述，结合当前页面内容（通过 get_page_text 获取）"
            "以及可选的 API 文档（通过 get_api_doc 获取），判断当前页面是否满足该断言。"
            "断言描述中可能包含 [Ref: 1]、[Ref: 2] 等占位符，对应下方的「参考资料」块（由 @api、@txt、@markdown、@docs、@pdf 拉取），请结合这些参考资料与页面内容完成判断。"
            "你也可主动调用 api_request、read_txt、read_markdown、read_docs、read_pdf 获取接口或文件内容再判断。"
            "你必须先调用 get_page_text 查看页面内容；若断言涉及接口或文档再调用 get_api_doc。"
            "最后你必须且只能调用 assert_success(理由) 或 assert_failure(理由) 之一给出结论，理由用中文简短说明。"
        )
        
        # Get custom prompts from organization and testcase
        org_id = str(getattr(project, 'org_id', '')) if project else None
        testcase_prompt = getattr(testcase, 'prompt_config', None) if testcase else None
        
        if org_id:
            try:
                from app.services.prompt_service import get_assertion_prompt_with_custom, ensure_default_prompts
                ensure_default_prompts(org_id)
                system_prompt = get_assertion_prompt_with_custom(org_id, base_system_prompt, testcase_prompt=testcase_prompt)
            except Exception as e:
                current_app.logger.warning("Failed to load custom assertion prompts: %s", e)
                system_prompt = base_system_prompt
        else:
            system_prompt = base_system_prompt
        
        llm = ChatOpenAI(
            model=model,
            openai_api_key=api_key,
            openai_api_base=base_url,
            temperature=0,
        )
        agent = create_agent(model=llm, tools=tools, system_prompt=system_prompt)
        result = agent.invoke({"messages": [HumanMessage(content=f"断言描述（含参考资料）：\n{assertion_for_agent}")]})
        messages = result.get("messages") or []

        for msg in messages:
            if isinstance(msg, AIMessage):
                content = (getattr(msg, "content", None) or "").strip()
                if content:
                    eval_logs.append({
                        "level": "INFO",
                        "tool": "ai_thought",
                        "message": f"思考/决策：{_truncate(content, 400)}",
                        "detail": None,
                    })
                for tc in getattr(msg, "tool_calls", []) or []:
                    name = tc.get("name", "?")
                    args = tc.get("args", {})
                    eval_logs.append({
                        "level": "INFO",
                        "tool": name,
                        "message": f"调用 {name}" + (f"，输入：{_truncate(str(args), 150)}" if args else ""),
                        "detail": {"input": args},
                    })
            elif isinstance(msg, ToolMessage):
                name = getattr(msg, "name", "tool")
                content = (getattr(msg, "content", None) or "")
                eval_logs.append({
                    "level": "INFO",
                    "tool": name,
                    "message": f"调用 {name} → 结果：{_truncate(str(content), 350)}",
                    "detail": {"output_preview": _truncate(str(content), 300)},
                })

        conclusion = "通过" if result_holder["passed"] else "未通过"
        eval_logs.append({
            "level": "INFO",
            "tool": "ai_assert_end",
            "message": f"结论：{conclusion} — {result_holder.get('message', '')}",
            "detail": {"passed": result_holder["passed"], "message": result_holder.get("message", "")},
        })
        return {
            "passed": result_holder["passed"],
            "message": result_holder.get("message", ""),
            "logs": eval_logs,
        }
    except Exception as e:
        current_app.logger.exception("Assertion evaluation failed: %s", e)
        eval_logs.append({
            "level": "ERROR",
            "tool": "ai_assert_error",
            "message": f"AI 断言评估异常：{str(e)}",
            "detail": None,
        })
        return {"passed": False, "message": str(e), "logs": eval_logs}
