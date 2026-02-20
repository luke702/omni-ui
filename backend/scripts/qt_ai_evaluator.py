# -*- coding: utf-8 -*-
"""
Qt AI 断言评估器 - 用于Qt自动化测试的AI断言评估
根据自然语言断言描述，使用 LLM Agent 评估当前界面是否满足断言条件。

功能：
1. 自然语言描述断言
2. 支持 @api(path)、@txt(url)、@markdown(url)、@docs(url)、@pdf(url) 工具引用
3. 获取屏幕文本（OCR）、窗口信息
4. AI Agent 自动判断断言是否通过
"""
import os
import sys
import json
from typing import Any, Dict, List, Optional, Callable

# 加载环境变量
def _load_env():
    """加载环境变量"""
    env_path = os.path.join(os.path.dirname(__file__), ".env.qt-runner")
    if os.path.isfile(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                os.environ.setdefault(k, v)


_load_env()


def _truncate(s: str, max_len: int = 600) -> str:
    """截断字符串"""
    if not s:
        return ""
    s = (s or "").strip()
    return (s[:max_len] + "…") if len(s) > max_len else s


def get_screen_text_via_ocr(image=None) -> str:
    """
    通过OCR获取屏幕文本
    如果传入image则使用该图片，否则截取当前屏幕
    """
    try:
        import pytesseract
        from PIL import ImageGrab, Image
        
        if image is None:
            try:
                image = ImageGrab.grab()
            except Exception:
                return "[无法截取屏幕]"
        
        # 尝试中文和英文识别
        try:
            text = pytesseract.image_to_string(image, lang='chi_sim+eng')
        except Exception:
            # 如果中文包不可用，使用默认
            text = pytesseract.image_to_string(image)
        
        return text.strip() or "[未识别到文本]"
    except ImportError:
        return "[OCR库未安装，无法提取文本]"
    except Exception as e:
        return f"[OCR识别失败: {e}]"


def get_window_info(app) -> Dict[str, Any]:
    """获取窗口信息"""
    info = {}
    try:
        win = app.window()
        if win:
            info['title'] = win.window_text() if hasattr(win, 'window_text') else ''
            info['class_name'] = win.class_name() if hasattr(win, 'class_name') else ''
            try:
                rect = win.rectangle()
                info['rect'] = [rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top]
            except Exception:
                pass
    except Exception:
        pass
    return info


def run_qt_assertion_evaluation(
    app: Any,
    assertion_text: str,
    log_func: Callable[[str, str], None],
    capture_screenshot: Callable[[], Any],
    openai_base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    project: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    使用 LLM Agent 评估Qt应用界面是否满足断言描述。
    
    Args:
        app: pywinauto Application 对象
        assertion_text: 自然语言断言描述（支持@api、@txt、@markdown、@docs、@pdf引用）
        log_func: 日志记录函数 (level, message)
        capture_screenshot: 截图函数，返回PIL Image
        openai_base_url: AI API 地址（可选，从环境变量读取）
        api_key: AI API Key（可选，从环境变量读取）
        project: 项目信息字典（用于解析相对URL）
    
    Returns:
        {
            "passed": bool,
            "message": str,
            "logs": [{"level", "tool", "message", "detail"}]
        }
    """
    result_holder = {"passed": False, "message": ""}
    eval_logs: List[Dict[str, Any]] = []
    
    # 获取配置
    if not api_key:
        api_key = os.environ.get("QT_RUNNER_API_KEY", "")
    if not openai_base_url:
        openai_base_url = os.environ.get("QT_RUNNER_OPENAI_URL", "https://api.deepseek.com/v1")
    
    if not api_key:
        err_msg = "未配置 AI API Key，无法进行 AI 断言评估"
        log_func("ERROR", err_msg)
        return {"passed": False, "message": err_msg, "logs": []}
    
    try:
        from langchain_openai import ChatOpenAI
        from langgraph.prebuilt import create_react_agent
        from langchain_core.tools import tool
        from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
    except ImportError as e:
        err_msg = f"LangChain/LangGraph 未安装，无法进行 AI 断言评估: {e}"
        log_func("ERROR", err_msg)
        return {"passed": False, "message": err_msg, "logs": []}
    
    # 导入引用解析模块
    try:
        from qt_assertion_refs import (
            build_assertion_with_refs,
            fetch_api_content,
            fetch_txt_content,
            fetch_markdown_content,
            fetch_docs_content,
            fetch_pdf_content,
        )
        refs_available = True
    except ImportError:
        refs_available = False
    
    try:
        # 解析断言文本中的 @api、@txt、@markdown、@docs、@pdf，拉取内容并注入上下文
        assertion_for_agent = assertion_text
        has_refs = False
        if refs_available:
            try:
                assertion_for_agent = build_assertion_with_refs(assertion_text, project)
                has_refs = assertion_for_agent != assertion_text
            except Exception as ref_err:
                log_func("WARN", f"AI 断言 @ 引用解析失败，将使用原文: {ref_err}")
        
        eval_logs.append({
            "level": "INFO",
            "tool": "ai_assert_start",
            "message": f"开始 AI 断言评估，断言描述：{_truncate(assertion_text, 200)}" + ("（已解析 @ 引用并注入参考资料）" if has_refs else ""),
            "detail": {"api_base": openai_base_url, "api_key_configured": bool(api_key)},
        })
        log_func("INFO", f"开始 AI 断言评估: {assertion_text[:100]}...")
        log_func("DEBUG", f"AI配置: base_url={openai_base_url}, api_key已配置={bool(api_key)}")
        
        # 定义工具函数
        @tool
        def get_screen_text() -> str:
            """获取当前屏幕的所有可见文本（通过OCR识别）。用于判断界面内容是否满足断言。"""
            try:
                image = capture_screenshot()
                if image is None:
                    return "[无法截取屏幕]"
                text = get_screen_text_via_ocr(image)
                return (text[:8000] + "...") if len(text) > 8000 else text
            except Exception as e:
                return f"[获取屏幕文本失败: {e}]"
        
        @tool
        def get_window_title() -> str:
            """获取当前窗口标题。"""
            try:
                info = get_window_info(app)
                return info.get('title', '[无窗口标题]')
            except Exception as e:
                return f"[获取窗口标题失败: {e}]"
        
        @tool
        def get_window_rect() -> str:
            """获取当前窗口的位置和大小信息。返回格式：left, top, width, height"""
            try:
                info = get_window_info(app)
                rect = info.get('rect', [])
                if rect:
                    return f"窗口位置: ({rect[0]}, {rect[1]}), 大小: {rect[2]}x{rect[3]}"
                return "[无法获取窗口位置]"
            except Exception as e:
                return f"[获取窗口位置失败: {e}]"
        
        @tool
        def api_request(path_or_url: str) -> str:
            """请求接口：GET 路径或完整 URL，返回响应内容。用于获取API数据进行对比。"""
            if refs_available:
                return fetch_api_content(path_or_url, project)
            return "[@api 工具不可用]"
        
        @tool
        def read_txt(path_or_url: str) -> str:
            """获取指定 URL 或路径的纯文本内容。"""
            if refs_available:
                return fetch_txt_content(path_or_url, project)
            return "[@txt 工具不可用]"
        
        @tool
        def read_markdown(path_or_url: str) -> str:
            """获取指定 URL 的 Markdown/文本内容。"""
            if refs_available:
                return fetch_markdown_content(path_or_url, project)
            return "[@markdown 工具不可用]"
        
        @tool
        def read_docs(path_or_url: str) -> str:
            """获取指定 URL 的 Word 文档(.docx)文本内容。"""
            if refs_available:
                return fetch_docs_content(path_or_url, project)
            return "[@docs 工具不可用]"
        
        @tool
        def read_pdf(path_or_url: str) -> str:
            """获取指定 URL 的 PDF 文本内容。"""
            if refs_available:
                return fetch_pdf_content(path_or_url, project)
            return "[@pdf 工具不可用]"
        
        @tool
        def assert_success(reason: str) -> str:
            """当你认为当前界面满足断言时调用，传入简短理由。调用后评估结束。"""
            result_holder["passed"] = True
            result_holder["message"] = reason or "通过"
            return "已记录为通过"
        
        @tool
        def assert_failure(reason: str) -> str:
            """当你认为当前界面不满足断言时调用，传入简短理由。调用后评估结束。"""
            result_holder["passed"] = False
            result_holder["message"] = reason or "未通过"
            return "已记录为未通过"
        
        tools = [
            get_screen_text,
            get_window_title,
            get_window_rect,
            api_request,
            read_txt,
            read_markdown,
            read_docs,
            read_pdf,
            assert_success,
            assert_failure,
        ]
        
        # 使用 langgraph API
        llm = ChatOpenAI(
            model="deepseek-chat",
            openai_api_key=api_key,
            openai_api_base=openai_base_url,
            temperature=0,
        )
        
        system_prompt = (
            "你是一个Qt桌面应用程序自动化测试断言评估助手。"
            "根据用户给出的断言描述，使用合适的工具判断断言是否通过。\n\n"
            "工具使用指南：\n"
            "1. get_screen_text: 获取当前界面屏幕文本（OCR识别），用于检查界面内容\n"
            "2. get_window_title: 获取当前窗口标题\n"
            "3. api_request(url): 请求API接口获取响应数据\n"
            "4. read_txt/read_markdown/read_docs/read_pdf: 读取外部文档内容\n\n"
            "断言中可能包含 [Ref: 1]、[Ref: 2] 等占位符，对应下方的「参考资料」块（由 @api、@txt 等工具自动拉取），请结合这些参考资料判断。\n\n"
            "判断流程：\n"
            "- 如果断言涉及界面内容，先调用 get_screen_text 或 get_window_title\n"
            "- 如果断言涉及API接口，先调用 api_request 请求接口\n"
            "- 如果断言涉及外部文档，调用 read_txt/read_docs/read_pdf 等\n"
            "- 最后必须调用 assert_success(理由) 或 assert_failure(理由) 给出结论\n\n"
            "示例：\n"
            "- '检查登录按钮是否显示' → 先调用 get_screen_text，再判断\n"
            "- '检查接口@api(/api/user)返回200' → 先调用 api_request，检查返回结果\n"
            "- '验证界面显示用户名张三' → 先调用 get_screen_text，检查是否包含张三"
        )
        
        agent = create_react_agent(llm, tools, prompt=system_prompt)
        
        log_func("DEBUG", f"调用 LLM Agent，断言文本: {assertion_text[:100]}...")
        
        result = agent.invoke({
            "messages": [HumanMessage(content=f"断言描述（含参考资料）：\n{assertion_for_agent}")]
        })
        
        messages = result.get("messages", [])
        output = ""
        for msg in reversed(messages):
            if hasattr(msg, 'content') and msg.content:
                output = str(msg.content)
                break
        
        eval_logs.append({
            "level": "INFO",
            "tool": "ai_response",
            "message": f"LLM响应: {_truncate(output, 500)}",
            "detail": {"output": output},
        })
        
        # 解析工具调用记录
        for msg in messages:
            # AIMessage with tool_calls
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
            # ToolMessage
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
        
        log_func("INFO", f"AI 断言评估完成: {conclusion} - {result_holder.get('message', '')}")
        
        return {
            "passed": result_holder["passed"],
            "message": result_holder.get("message", ""),
            "logs": eval_logs,
        }
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        error_msg = f"AI 断言评估异常: {str(e)}"
        log_func("ERROR", f"{error_msg}\n{error_detail}")
        eval_logs.append({
            "level": "ERROR",
            "tool": "ai_assert_error",
            "message": error_msg,
            "detail": {"error": str(e), "traceback": error_detail},
        })
        return {"passed": False, "message": str(e), "logs": eval_logs}


# 简单测试
if __name__ == "__main__":
    print("Qt AI Evaluator 模块")
    print("使用方法：")
    print("  from qt_ai_evaluator import run_qt_assertion_evaluation")
    print("  result = run_qt_assertion_evaluation(app, '断言描述', log_func, capture_screenshot)")
    print("\n支持的 @ 引用工具：")
    print("  @api(path)     - GET接口获取响应")
    print("  @txt(url)      - 获取纯文本内容")
    print("  @markdown(url) - 获取Markdown内容")
    print("  @docs(url)     - 获取Word文档内容")
    print("  @pdf(url)      - 获取PDF文档内容")
