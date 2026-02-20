# -*- coding: utf-8 -*-
"""
Qt AI 断言中的 @ 引用解析：@api、@txt、@markdown、@docs、@pdf。
在执行步骤中读取这些引用，拉取内容并注入到断言上下文中供 Agent 判断。

与Web端类似，但Qt端支持：
1. 自然语言描述断言
2. @api(path) - GET接口获取响应
3. @txt(url) - 获取纯文本内容
4. @markdown(url) - 获取Markdown内容
5. @docs(url) - 获取Word文档内容
6. @pdf(url) - 获取PDF文档内容
"""
import re
from typing import Any, Dict, List, Optional, Tuple


# 匹配 @tool(path_or_url)，支持英文括号 () 与中文全角括号 （）
_REF_PATTERN = re.compile(
    r"@(api|txt|markdown|docs|pdf)\s*[(\uFF08]\s*([^)\uFF09]+)\s*[)\uFF09]",
    re.IGNORECASE,
)

# 单条内容最大长度，避免撑爆 prompt
_MAX_REF_CONTENT = 6000


def _resolve_url(path_or_url: str, project: Optional[Dict] = None) -> str:
    """将相对路径解析为完整 URL；若已是 http(s) 则原样返回。"""
    s = (path_or_url or "").strip().strip('"\'')
    if not s:
        return ""
    if s.startswith("http://") or s.startswith("https://"):
        return s
    # Qt项目可能有base_url配置
    base = ""
    if project:
        base = (project.get("base_url") or "").strip().rstrip("/")
    if not base:
        return s
    return base + ("/" if not s.startswith("/") else "") + s.lstrip("/")


def _fetch_text(url: str, timeout: int = 10) -> str:
    """GET URL 并返回 UTF-8 文本。"""
    try:
        import urllib.request
        req = urllib.request.Request(url, headers={"User-Agent": "QtAssertionRef/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception as e:
        return f"[获取失败: {url} -> {e}]"


def _fetch_api(path_or_url: str, project: Optional[Dict] = None) -> str:
    """@api：GET 接口，返回响应文本或 JSON 字符串。"""
    url = _resolve_url(path_or_url, project)
    if not url:
        return "[@api 未指定路径且项目无 base URL]"
    raw = _fetch_text(url, timeout=15)
    if len(raw) > _MAX_REF_CONTENT:
        raw = raw[:_MAX_REF_CONTENT] + "\n…(已截断)"
    return raw


def _fetch_txt(path_or_url: str, project: Optional[Dict] = None) -> str:
    """@txt：GET URL 作为纯文本。"""
    url = _resolve_url(path_or_url, project)
    if not url:
        return "[@txt 未指定 URL]"
    raw = _fetch_text(url, timeout=10)
    if len(raw) > _MAX_REF_CONTENT:
        raw = raw[:_MAX_REF_CONTENT] + "\n…(已截断)"
    return raw


def _fetch_markdown(path_or_url: str, project: Optional[Dict] = None) -> str:
    """@markdown：同 txt，GET 后按文本使用。"""
    return _fetch_txt(path_or_url, project)


def _fetch_docs(path_or_url: str, project: Optional[Dict] = None) -> str:
    """@docs：GET URL 作为 .docx，提取文本。"""
    url = _resolve_url(path_or_url, project)
    if not url:
        return "[@docs 未指定 URL]"
    try:
        import urllib.request
        from io import BytesIO
        req = urllib.request.Request(url, headers={"User-Agent": "QtAssertionRef/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            buf = r.read()
        try:
            from docx import Document
            doc = Document(BytesIO(buf))
            parts = [p.text for p in doc.paragraphs]
            text = "\n".join(parts).strip()
            if len(text) > _MAX_REF_CONTENT:
                text = text[:_MAX_REF_CONTENT] + "\n…(已截断)"
            return text or "[文档无文本内容]"
        except ImportError:
            return "[未安装 python-docx，无法解析 .docx]"
    except Exception as e:
        return f"[获取/解析 docs 失败: {e}]"


def _fetch_pdf(path_or_url: str, project: Optional[Dict] = None) -> str:
    """@pdf：GET URL 作为 PDF，提取文本。"""
    url = _resolve_url(path_or_url, project)
    if not url:
        return "[@pdf 未指定 URL]"
    try:
        import urllib.request
        from io import BytesIO
        req = urllib.request.Request(url, headers={"User-Agent": "QtAssertionRef/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            buf = r.read()
        try:
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(buf))
            parts = []
            for p in reader.pages:
                t = p.extract_text()
                if t:
                    parts.append(t)
            text = "\n".join(parts).strip()
            if len(text) > _MAX_REF_CONTENT:
                text = text[:_MAX_REF_CONTENT] + "\n…(已截断)"
            return text or "[PDF 无文本内容]"
        except ImportError:
            return "[未安装 pypdf，无法解析 PDF]"
    except Exception as e:
        return f"[获取/解析 PDF 失败: {e}]"


_FETCHERS = {
    "api": _fetch_api,
    "txt": _fetch_txt,
    "markdown": _fetch_markdown,
    "docs": _fetch_docs,
    "pdf": _fetch_pdf,
}


# 供 Agent 作为 tool 调用
def fetch_api_content(path_or_url: str, project: Optional[Dict] = None) -> str:
    return _fetch_api(path_or_url, project)


def fetch_txt_content(path_or_url: str, project: Optional[Dict] = None) -> str:
    return _fetch_txt(path_or_url, project)


def fetch_markdown_content(path_or_url: str, project: Optional[Dict] = None) -> str:
    return _fetch_markdown(path_or_url, project)


def fetch_docs_content(path_or_url: str, project: Optional[Dict] = None) -> str:
    return _fetch_docs(path_or_url, project)


def fetch_pdf_content(path_or_url: str, project: Optional[Dict] = None) -> str:
    return _fetch_pdf(path_or_url, project)


def resolve_assertion_refs(
    assertion_text: str,
    project: Optional[Dict] = None,
) -> Tuple[str, List[Tuple[str, str]]]:
    """
    解析断言文本中的 @api(...)、@txt(...)、@markdown(...)、@docs(...)、@pdf(...)，
    拉取内容并替换为占位符，返回 (带占位符的断言文本, [(占位符标签, 内容), ...])。
    Agent 侧将占位符与参考资料一起拼成最终 prompt。
    """
    if not assertion_text or not assertion_text.strip():
        return assertion_text, []

    refs_content: List[Tuple[str, str]] = []
    seen: dict = {}  # (tool, arg) -> ref_index, 去重

    def repl(m: re.Match) -> str:
        tool = m.group(1).lower()
        arg = m.group(2).strip().strip('"\'')
        key = (tool, arg)
        if key in seen:
            return f"[Ref: {seen[key]}]"
        fetcher = _FETCHERS.get(tool)
        if not fetcher:
            return m.group(0)
        content = fetcher(arg, project)
        idx = len(refs_content) + 1
        seen[key] = idx
        refs_content.append((f"[Ref: {idx}] @{tool}({arg})", content))
        return f"[Ref: {idx}]"

    expanded = _REF_PATTERN.sub(repl, assertion_text)
    return expanded, refs_content


def build_assertion_with_refs(assertion_text: str, project: Optional[Dict] = None) -> str:
    """
    解析 @ 引用并拼成给 Agent 的完整断言描述（断言句 + 参考资料块）。
    执行步骤中调用此函数得到最终传入 run_qt_assertion_evaluation 的文本。
    """
    expanded, refs_content = resolve_assertion_refs(assertion_text, project)
    if not refs_content:
        return expanded
    ref_block = "参考资料（由 @api、@txt、@markdown、@docs、@pdf 拉取）：\n"
    for label, content in refs_content:
        ref_block += f"\n{label}\n{content}\n"
    return expanded + "\n\n" + ref_block
