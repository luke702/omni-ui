"""Run test case steps with Playwright (called from Celery task with shared browser)."""
import os
import shutil
import time
import uuid
from typing import Any, Optional
from datetime import datetime

from flask import current_app
# 导入中文字体配置
from playwright_font_config import get_browser_context_args, setup_chinese_environment


def _emit_ws_progress(execution_id: str, step_index: int, step_name: str, status: str, 
                      message: str = None, screenshot_url: str = None, error: str = None):
    """Emit WebSocket progress update (non-blocking)."""
    try:
        from app.websocket import emit_progress
        emit_progress(execution_id, step_index, step_name, status, message, screenshot_url, error)
    except Exception:
        pass  # WebSocket not available in worker context


def _emit_ws_execution_status(execution_id: str, status: str, error: str = None):
    """Emit WebSocket execution status update (non-blocking)."""
    try:
        from app.websocket import emit_execution_status
        emit_execution_status(execution_id, status, error)
    except Exception:
        pass


def run_testcase_steps(
    execution_id: str,
    browser: Any,
    get_screenshot_store: Any,
) -> None:
    """
    Load execution record, test case, project; run steps with page; log and update record.
    browser: playwright Browser instance (from worker).
    """
    from app.extensions import db
    from app.models import ExecutionRecord, ExecutionLog, TestCase, Project
    from app.services.step_mapper import can_execute_by_rules, execute_by_rule, normalize_step
    from app.services.agent.agent_builder import agent_execute_step
    from app.services.agent.tools import tool_assert_text

    try:
        eid = uuid.UUID(execution_id) if isinstance(execution_id, str) else execution_id
    except (ValueError, TypeError):
        current_app.logger.warning("Invalid execution_id: %s", execution_id)
        return
    record = db.session.get(ExecutionRecord, eid)
    if not record or record.status not in ("pending", "running"):
        return
    record.status = "running"
    record.start_time = datetime.utcnow()
    db.session.commit()
    
    # WebSocket: emit execution started
    _emit_ws_execution_status(str(execution_id), "running")

    testcase = db.session.get(TestCase, record.testcase_id)
    project = db.session.get(Project, testcase.project_id) if testcase else None
    steps = (testcase.steps or []) if testcase else []
    if not isinstance(steps, list):
        steps = []
    screenshot_store = get_screenshot_store()
    screenshots: list = []

    def _add_log(seq: int, level: str, message: str, tool: str = "", detail: dict = None):
        entry = ExecutionLog(
            execution_id=record.id,
            seq=seq,
            level=level,
            message=message or " ",
            tool=tool or None,
            detail=detail,
            timestamp=datetime.utcnow(),
        )
        db.session.add(entry)
        db.session.commit()

    def _take_step_screenshot(page_any, step_seq: int) -> Optional[str]:
        """每步执行后截一张图，保证执行详情有截图可看。"""
        if not screenshot_store:
            return None
        try:
            from app.services.agent.tools import tool_screenshot
            r = tool_screenshot(page_any)
            buf = r.get("screenshot_bytes")
            if buf:
                return screenshot_store.save(str(execution_id), buf, step_seq)
        except Exception:
            pass
        return None

    # 开始日志
    _add_log(0, "INFO", f"开始执行，共 {len(steps)} 步", tool="start")
    if not steps:
        _add_log(1, "INFO", "无步骤，直接通过", tool="none")
        record.status = "passed"
        record.end_time = datetime.utcnow()
        db.session.commit()
        return

    try:
        # 设置中文环境
        setup_chinese_environment()
        
        base_dir = current_app.config.get("SCREENSHOT_STORAGE_PATH", "static/executions")
        video_dir = os.path.join(base_dir, str(execution_id))
        os.makedirs(video_dir, exist_ok=True)
        record_video = True
        try:
            # 使用优化的浏览器上下文参数，解决中文乱码问题
            context_args = get_browser_context_args()
            context_args["record_video_dir"] = video_dir
            context = browser.new_context(**context_args)
            context.set_default_timeout(15000)
            page = context.new_page()
            # 设置页面编码
            page.set_extra_http_headers({
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Accept-Charset": "utf-8"
            })
        except Exception as e:
            err_msg = str(e).lower()
            if "ffmpeg" in err_msg or "executable" in err_msg or "doesn't exist" in err_msg:
                current_app.logger.warning("Video recording skipped (ffmpeg missing?). Run: python -m playwright install ffmpeg. Error: %s", e)
                try:
                    context.close()
                except Exception:
                    pass
                record_video = False
                # 使用优化的浏览器上下文参数，解决中文乱码问题
                context_args = get_browser_context_args()
                context = browser.new_context(**context_args)
                context.set_default_timeout(15000)
                page = context.new_page()
                # 设置页面编码
                page.set_extra_http_headers({
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "Accept-Charset": "utf-8"
                })
            else:
                raise
        # 传统执行模式：每步执行结果即为断言结论——成功则继续，异常则立即终止
        is_ai_mode = getattr(record, "execution_mode", None) == "ai"
        try:
            for seq, step in enumerate(steps):
                step_seq = seq + 1
                # 按录制间隔等待（delay_before_ms），复现录制时的 2–3s 等资源加载
                delay_ms = step.get("delay_before_ms") or 0
                if delay_ms > 0:
                    delay_sec = min(int(delay_ms), 10000) / 1000.0
                    time.sleep(delay_sec)
                    _add_log(step_seq * 1000, "INFO", f"等待 {delay_ms} ms（录制间隔）", tool="delay")
                step_norm = normalize_step(step)
                # WebSocket: emit step started
                _emit_ws_progress(
                    str(execution_id), step_seq, 
                    step_norm.get("action") or "step", 
                    "running",
                    message=f"正在执行: {step_norm.get('action', 'step')}"
                )
                log_entry = ExecutionLog(
                    execution_id=record.id,
                    seq=step_seq,
                    level="INFO",
                    message="",
                    tool=step_norm.get("action") or "step",
                    timestamp=datetime.utcnow(),
                )
                try:
                    if can_execute_by_rules(step_norm):
                        result = execute_by_rule(
                            step_norm,
                            page,
                            project=project,
                            execution_id=execution_id,
                            step_seq=step_seq,
                            screenshot_store=screenshot_store,
                        )
                    elif is_ai_mode:
                        # AI 模式：规则无法执行的步骤交给 Agent 兜底
                        result = agent_execute_step(step_norm, page, project=project, testcase=testcase)
                    else:
                        # 传统模式：完全不用 AI，规则无法执行的步骤直接失败
                        action = step_norm.get("action") or "unknown"
                        err_msg = f"传统执行不支持该步骤（action={action}），请使用 AI 执行或调整步骤为规则可执行类型"
                        _add_log(step_seq * 1000 + 1, "ERROR", err_msg, tool="unsupported")
                        log_entry.level = "ERROR"
                        log_entry.message = err_msg
                        try:
                            shot_url = _take_step_screenshot(page, step_seq)
                            if shot_url:
                                screenshots.append({"seq": step_seq, "url": shot_url})
                                log_entry.detail = {"screenshot_url": shot_url}
                        except Exception:
                            pass
                        db.session.add(log_entry)
                        db.session.commit()
                        record.status = "failed"
                        record.error_message = err_msg
                        record.end_time = datetime.utcnow()
                        record.screenshots = screenshots
                        db.session.commit()
                        return

                    msg = result.get("message", "ok")
                    log_entry.message = msg or "完成"
                    # 每步都截一张图（若本步已带 screenshot_url 则沿用，否则自动截）
                    shot_url = result.get("screenshot_url") or _take_step_screenshot(page, step_seq)
                    if shot_url:
                        screenshots.append({"seq": step_seq, "url": shot_url})
                        log_entry.detail = {"screenshot_url": shot_url}
                    db.session.add(log_entry)
                    db.session.commit()
                    
                    # WebSocket: emit step completed
                    _emit_ws_progress(
                        str(execution_id), step_seq,
                        step_norm.get("action") or "step",
                        "passed",
                        message=msg or "完成",
                        screenshot_url=shot_url
                    )

                    # 传统执行：仅读取「断言规则」执行并写执行记录；AI 执行不跑传统断言
                    if not is_ai_mode:
                        assertion_text = (step_norm.get("assertion") or "").strip()
                        if assertion_text:
                            action = step_norm.get("action")
                            selector = step_norm.get("selector") or ""
                            if action == "assert_text":
                                _add_log(step_seq * 10 + 1, "INFO", f"断言: 通过(预期包含: {assertion_text[:80]}{'…' if len(assertion_text) > 80 else ''})", tool="assert_ok")
                            elif selector:
                                try:
                                    tool_assert_text(
                                        page,
                                        selector=selector,
                                        value=assertion_text,
                                        assertion_scope=step_norm.get("assertion_scope", "nearby"),
                                        assertion_scope_nodes=step_norm.get("assertion_scope_nodes", 10),
                                    )
                                    scope_desc = step_norm.get("assertion_scope", "nearby")
                                    _add_log(step_seq * 10 + 1, "INFO", f"断言: 通过(范围={scope_desc}, 预期包含: {assertion_text[:60]}{'…' if len(assertion_text) > 60 else ''})", tool="assert_ok")
                                except Exception as assert_err:
                                    _add_log(step_seq * 10 + 1, "ERROR", f"断言: 失败 — {assert_err}", tool="assert_fail")
                                    log_entry.message = (log_entry.message or "") + f" [断言失败] {assert_err}"
                                    db.session.commit()
                                    record.status = "failed"
                                    record.error_message = str(assert_err)
                                    record.end_time = datetime.utcnow()
                                    record.screenshots = screenshots
                                    db.session.commit()
                                    return
                            else:
                                _add_log(step_seq * 10 + 1, "INFO", "断言: 跳过(本操作无选择器，无法校验文本)", tool="assert_skip")
                        else:
                            _add_log(step_seq * 10 + 1, "INFO", "断言: 跳过(未设置)", tool="assert_skip")

                    # AI 执行：仅读取「AI断言规则」评估，不通过则终止；为空则跳过
                    ai_assertion_text = (step_norm.get("ai_assertion") or "").strip()
                    if is_ai_mode:
                        if not ai_assertion_text:
                            _add_log(step_seq * 10 + 2, "INFO", "AI断言: 跳过(未设置)", tool="ai_assert_skip")
                    if is_ai_mode and ai_assertion_text:
                        from app.services.agent.assertion_evaluator import run_assertion_evaluation
                        eval_result = run_assertion_evaluation(
                            page, ai_assertion_text, project=project, testcase=testcase
                        )
                        # 将 AI 执行过程（思考、决策、工具调用与结果）按执行日志格式写入
                        for i, log_item in enumerate(eval_result.get("logs") or []):
                            _add_log(
                                step_seq * 100 + (i + 1),
                                log_item.get("level", "INFO"),
                                log_item.get("message", ""),
                                tool=log_item.get("tool", ""),
                                detail=log_item.get("detail"),
                            )
                        if not eval_result.get("passed"):
                            log_entry.message = (log_entry.message or "") + " [AI断言: 未通过] " + (eval_result.get("message") or "")
                            db.session.commit()
                            record.status = "failed"
                            record.error_message = "AI断言未通过: " + (eval_result.get("message") or "未通过")
                            record.end_time = datetime.utcnow()
                            record.screenshots = screenshots
                            db.session.commit()
                            return
                except Exception as e:
                    log_entry.level = "ERROR"
                    # 记录更详细的错误信息，包括选择器等上下文
                    action = step_norm.get("action") or "unknown"
                    selector = step_norm.get("selector") or ""
                    value = step_norm.get("value") or ""
                    error_detail = str(e)
                    if selector:
                        error_detail = f"{action}(selector={selector}): {e}"
                    elif value:
                        error_detail = f"{action}(value={value[:50]}{'…' if len(value) > 50 else ''}): {e}"
                    else:
                        error_detail = f"{action}: {e}"
                    log_entry.message = error_detail
                    # 失败时也截一张图
                    try:
                        shot_url = _take_step_screenshot(page, step_seq)
                        if shot_url:
                            screenshots.append({"seq": step_seq, "url": shot_url})
                            log_entry.detail = {"screenshot_url": shot_url, "error": str(e), "selector": selector, "action": action}
                    except Exception:
                        pass
                    db.session.add(log_entry)
                    db.session.commit()
                    record.status = "failed"
                    record.error_message = error_detail
                    record.end_time = datetime.utcnow()
                    record.screenshots = screenshots
                    db.session.commit()
                    # WebSocket: emit step failed
                    _emit_ws_progress(
                        str(execution_id), step_seq,
                        step_norm.get("action") or "step",
                        "failed",
                        error=error_detail,
                        screenshot_url=shot_url if shot_url else None
                    )
                    _emit_ws_execution_status(str(execution_id), "failed", error_detail)
                    return
        finally:
            video_obj = (page.video if page else None) if record_video else None
            page.close()
            context.close()
            if video_obj:
                try:
                    src = video_obj.path()
                    dest = os.path.join(video_dir, "recording.webm")
                    shutil.move(str(src), dest)
                    record.video_url = f"/static/executions/{execution_id}/recording.webm"
                except Exception as e:
                    current_app.logger.warning("Save execution video failed: %s", e)
        _add_log(len(steps) + 1, "INFO", "全部步骤执行完成", tool="end")
        record.status = "passed"
        # WebSocket: emit execution passed
        _emit_ws_execution_status(str(execution_id), "passed")
    except Exception as e:
        current_app.logger.exception("Execution failed")
        record.status = "failed"
        record.error_message = str(e)
        # WebSocket: emit execution failed
        _emit_ws_execution_status(str(execution_id), "failed", str(e))
    finally:
        record.end_time = record.end_time or datetime.utcnow()
        record.screenshots = screenshots
        db.session.commit()
