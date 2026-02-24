"""Run test case steps with Playwright (called from Celery task with shared browser)."""
import os
import shutil
import time
import uuid
import logging
from typing import Any, Optional
from datetime import datetime

from flask import current_app
# 导入中文字体配置
from playwright_font_config import get_browser_context_args, setup_chinese_environment
from app.utils.playwright_browser import get_playwright_browsers_path

logger = logging.getLogger(__name__)


def _playwright_ffmpeg_available() -> bool:
    """检测当前 Playwright 浏览器目录下的 ffmpeg 是否已安装（录屏需要）。"""
    base = get_playwright_browsers_path()
    exe_name = "ffmpeg-win64.exe" if os.name == "nt" else "ffmpeg"
    candidates = [base] if base else []
    if not base or not os.path.isdir(base):
        logger.info(
            f"[执行器] 未检测到 ffmpeg：浏览器目录不存在: {base!r}。"
            "如需录屏，请执行: python backend/scripts/download_ffmpeg.py "
            "并运行 python backend/scripts/install_ffmpeg_from_zip.py 或 playwright install ffmpeg"
        )
        return False
    try:
        for name in os.listdir(base):
            if name.startswith("ffmpeg-"):
                path = os.path.join(base, name, exe_name)
                if os.path.isfile(path):
                    logger.info(f"[执行器] 检测到 ffmpeg: {path}")
                    return True
    except OSError:
        pass
    logger.info(
        f"[执行器] 未检测到 ffmpeg，已检查目录: {candidates}。"
        "如需录屏，请执行: python backend/scripts/download_ffmpeg.py "
        "并运行 python backend/scripts.install_ffmpeg_from_zip.py 或 playwright install ffmpeg"
    )
    return False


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
        logger.error(f"[执行器] 无效的execution_id: {execution_id}")
        current_app.logger.warning("Invalid execution_id: %s", execution_id)
        return
    
    logger.info(f"[执行器] 开始加载执行记录: execution_id={execution_id}")
    record = db.session.get(ExecutionRecord, eid)
    if not record or record.status not in ("pending", "running"):
        logger.warning(f"[执行器] 执行记录不存在或状态不正确: execution_id={execution_id}, status={record.status if record else 'None'}")
        return
    
    logger.debug(f"[执行器] 执行记录详情: execution_id={execution_id}, testcase_id={record.testcase_id}, mode={getattr(record, 'execution_mode', 'traditional')}")
    
    record.status = "running"
    record.start_time = datetime.utcnow()
    db.session.commit()
    
    logger.info(f"[执行器] 执行状态更新为running: execution_id={execution_id}")
    
    # WebSocket: emit execution started
    _emit_ws_execution_status(str(execution_id), "running")

    testcase = db.session.get(TestCase, record.testcase_id)
    project = db.session.get(Project, testcase.project_id) if testcase else None
    steps = (testcase.steps or []) if testcase else []
    if not isinstance(steps, list):
        steps = []
    
    logger.info(f"[执行器] 用例信息: execution_id={execution_id}, testcase_name={testcase.name if testcase else 'Unknown'}, steps_count={len(steps)}, project_name={project.name if project else 'None'}")
    # Project 模型当前没有 base_url 字段，这里仅输出已有的 url 信息，避免 AttributeError
    logger.debug(
        f"[执行器] 项目配置: project_id={project.id if project else 'None'}, "
        f"url={getattr(project, 'url', None) if project else 'None'}"
    )
    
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
    logger.info(f"[执行器] 开始执行步骤: execution_id={execution_id}, total_steps={len(steps)}")
    _add_log(0, "INFO", f"开始执行，共 {len(steps)} 步", tool="start")
    if not steps:
        logger.warning(f"[执行器] 用例无步骤: execution_id={execution_id}")
        _add_log(1, "INFO", "无步骤，直接通过", tool="none")
        record.status = "passed"
        record.end_time = datetime.utcnow()
        db.session.commit()
        return

    try:
        # 设置中文环境
        logger.debug(f"[执行器] 设置中文环境: execution_id={execution_id}")
        setup_chinese_environment()
        
        rel_base = current_app.config.get("SCREENSHOT_STORAGE_PATH", "static/executions")
        # 与 app.__init__ 中的 _screenshot_dir 保持一致：backend/static/executions
        _backend_root = os.path.dirname(current_app.root_path)  # current_app.root_path == backend/app
        base_dir = os.path.join(_backend_root, rel_base) if not os.path.isabs(rel_base) else rel_base
        video_dir = os.path.join(base_dir, str(execution_id))
        os.makedirs(video_dir, exist_ok=True)
        logger.debug(f"[执行器] 创建视频目录: execution_id={execution_id}, path={video_dir}")
        
        # 仅当 Playwright 的 ffmpeg 已安装时才开启录屏，否则不传 record_video_dir，避免浏览器报错但视频文件不存在
        record_video = _playwright_ffmpeg_available()
        if not record_video:
            logger.info(
                f"[执行器] ffmpeg 未检测到，本次执行不录制视频。"
                "如需录屏，请确保已按提示安装 ffmpeg。"
            )
        logger.debug(f"[执行器] 创建浏览器上下文(录屏={record_video}): execution_id={execution_id}")
        # 使用优化的浏览器上下文参数，解决中文乱码问题
        context_args = get_browser_context_args()
        if record_video:
            context_args["record_video_dir"] = video_dir
            # 提高录屏清晰度：使用配置的分辨率，并设置相同 viewport 避免缩放模糊
            vw = current_app.config.get("PLAYWRIGHT_VIDEO_WIDTH", 1280)
            vh = current_app.config.get("PLAYWRIGHT_VIDEO_HEIGHT", 720)
            context_args["record_video_size"] = {"width": vw, "height": vh}
            context_args["viewport"] = {"width": vw, "height": vh}
        context = browser.new_context(**context_args)
        context.set_default_timeout(15000)
        logger.info(f"[执行器] 浏览器上下文已创建: execution_id={execution_id}, timeout=15000ms")
        
        page = context.new_page()
        # 设置页面编码
        page.set_extra_http_headers({
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Charset": "utf-8"
        })
        logger.debug(f"[执行器] 页面已创建并设置中文编码: execution_id={execution_id}")
        # 传统执行模式：每步执行结果即为断言结论——成功则继续，异常则立即终止
        is_ai_mode = getattr(record, "execution_mode", None) == "ai"
        logger.info(f"[执行器] 执行模式: execution_id={execution_id}, is_ai_mode={is_ai_mode}")
        try:
            for seq, step in enumerate(steps):
                step_seq = seq + 1
                logger.info(f"[执行器] 开始执行步骤 {step_seq}/{len(steps)}: execution_id={execution_id}")
                
                # 按录制间隔等待（delay_before_ms），复现录制时的 2–3s 等资源加载
                delay_ms = step.get("delay_before_ms") or 0
                if delay_ms > 0:
                    delay_sec = min(int(delay_ms), 10000) / 1000.0
                    logger.debug(f"[执行器] 等待录制间隔: execution_id={execution_id}, step={step_seq}, delay={delay_ms}ms")
                    time.sleep(delay_sec)
                    _add_log(step_seq * 1000, "INFO", f"等待 {delay_ms} ms（录制间隔）", tool="delay")
                
                step_norm = normalize_step(step)
                action = step_norm.get("action") or "step"
                selector = step_norm.get("selector") or ""
                value = step_norm.get("value") or ""
                
                logger.debug(f"[执行器] 步骤详情: execution_id={execution_id}, step={step_seq}, action={action}, selector={selector[:50] if selector else 'None'}, value={value[:50] if value else 'None'}")
                
                # 若当前步是 wait_for_selector(sel)，且上一步是 click(sel)，说明点击后页面已跳转/元素已消失，跳过等待避免超时
                skip_redundant_wait = False
                if seq > 0 and action == "wait_for_selector" and selector:
                    prev_norm = normalize_step(steps[seq - 1])
                    if prev_norm.get("action") == "click" and (prev_norm.get("selector") or "").strip() == selector.strip():
                        skip_redundant_wait = True
                        logger.info(
                            f"[执行器] 跳过冗余等待: execution_id={execution_id}, step={step_seq}, "
                            "上一步已点击同一元素，页面可能已跳转"
                        )
                
                # WebSocket: emit step started
                _emit_ws_progress(
                    str(execution_id), step_seq, 
                    action, 
                    "running",
                    message=f"正在执行: {action}"
                )
                log_entry = ExecutionLog(
                    execution_id=record.id,
                    seq=step_seq,
                    level="INFO",
                    message="",
                    tool=action,
                    timestamp=datetime.utcnow(),
                )
                try:
                    if skip_redundant_wait:
                        result = {"message": "跳过（上一步已点击该元素，页面已跳转）"}
                    elif can_execute_by_rules(step_norm):
                        logger.debug(f"[执行器] 使用规则执行: execution_id={execution_id}, step={step_seq}, action={action}")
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
                        logger.info(f"[执行器] 使用AI Agent执行: execution_id={execution_id}, step={step_seq}, action={action}")
                        result = agent_execute_step(step_norm, page, project=project, testcase=testcase)
                    else:
                        # 传统模式：完全不用 AI，规则无法执行的步骤直接失败
                        err_msg = f"传统执行不支持该步骤（action={action}），请使用 AI 执行或调整步骤为规则可执行类型"
                        logger.error(f"[执行器] 步骤不支持: execution_id={execution_id}, step={step_seq}, action={action}")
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
                    logger.info(f"[执行器] 步骤执行成功: execution_id={execution_id}, step={step_seq}, result={msg[:100] if msg else 'ok'}")
                    log_entry.message = msg or "完成"
                    # 每步都截一张图（若本步已带 screenshot_url 则沿用，否则自动截）
                    shot_url = result.get("screenshot_url") or _take_step_screenshot(page, step_seq)
                    if shot_url:
                        screenshots.append({"seq": step_seq, "url": shot_url})
                        log_entry.detail = {"screenshot_url": shot_url}
                        logger.debug(f"[执行器] 步骤截图已保存: execution_id={execution_id}, step={step_seq}, url={shot_url}")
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
                            logger.debug(f"[执行器] 开始传统断言: execution_id={execution_id}, step={step_seq}, assertion={assertion_text[:80]}")
                            action = step_norm.get("action")
                            selector = step_norm.get("selector") or ""
                            if action == "assert_text":
                                logger.info(f"[执行器] 断言通过(assert_text): execution_id={execution_id}, step={step_seq}")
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
                                    logger.info(f"[执行器] 断言通过: execution_id={execution_id}, step={step_seq}, scope={scope_desc}")
                                    _add_log(step_seq * 10 + 1, "INFO", f"断言: 通过(范围={scope_desc}, 预期包含: {assertion_text[:60]}{'…' if len(assertion_text) > 60 else ''})", tool="assert_ok")
                                except Exception as assert_err:
                                    logger.error(f"[执行器] 断言失败: execution_id={execution_id}, step={step_seq}, error={assert_err}")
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
                                logger.debug(f"[执行器] 跳过断言(无选择器): execution_id={execution_id}, step={step_seq}")
                                _add_log(step_seq * 10 + 1, "INFO", "断言: 跳过(本操作无选择器，无法校验文本)", tool="assert_skip")
                        else:
                            logger.debug(f"[执行器] 跳过断言(未设置): execution_id={execution_id}, step={step_seq}")
                            _add_log(step_seq * 10 + 1, "INFO", "断言: 跳过(未设置)", tool="assert_skip")

                    # AI 执行：仅读取「AI断言规则」评估，不通过则终止；为空则跳过
                    ai_assertion_text = (step_norm.get("ai_assertion") or "").strip()
                    if is_ai_mode:
                        if not ai_assertion_text:
                            logger.debug(f"[执行器] 跳过AI断言(未设置): execution_id={execution_id}, step={step_seq}")
                            _add_log(step_seq * 10 + 2, "INFO", "AI断言: 跳过(未设置)", tool="ai_assert_skip")
                    if is_ai_mode and ai_assertion_text:
                        logger.info(f"[执行器] 开始AI断言评估: execution_id={execution_id}, step={step_seq}, assertion={ai_assertion_text[:80]}")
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
                            logger.error(f"[执行器] AI断言未通过: execution_id={execution_id}, step={step_seq}, message={eval_result.get('message', '')}")
                            log_entry.message = (log_entry.message or "") + " [AI断言: 未通过] " + (eval_result.get("message") or "")
                            db.session.commit()
                            record.status = "failed"
                            record.error_message = "AI断言未通过: " + (eval_result.get("message") or "未通过")
                            record.end_time = datetime.utcnow()
                            record.screenshots = screenshots
                            db.session.commit()
                            return
                        else:
                            logger.info(f"[执行器] AI断言通过: execution_id={execution_id}, step={step_seq}")
                except Exception as e:
                    logger.error(f"[执行器] 步骤执行异常: execution_id={execution_id}, step={step_seq}, error={str(e)[:200]}", exc_info=True)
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
                    logger.debug(f"[执行器] 错误详情: execution_id={execution_id}, step={step_seq}, action={action}, selector={selector[:50] if selector else 'None'}")
                    # 失败时也截一张图
                    try:
                        shot_url = _take_step_screenshot(page, step_seq)
                        if shot_url:
                            screenshots.append({"seq": step_seq, "url": shot_url})
                            log_entry.detail = {"screenshot_url": shot_url, "error": str(e), "selector": selector, "action": action}
                            logger.debug(f"[执行器] 失败步骤截图已保存: execution_id={execution_id}, step={step_seq}, url={shot_url}")
                    except Exception:
                        pass
                    db.session.add(log_entry)
                    db.session.commit()
                    record.status = "failed"
                    record.error_message = error_detail
                    record.end_time = datetime.utcnow()
                    record.screenshots = screenshots
                    db.session.commit()
                    logger.warning(f"[执行器] 执行失败已记录: execution_id={execution_id}, error={error_detail[:100]}")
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
            logger.debug(f"[执行器] 清理浏览器资源: execution_id={execution_id}, record_video={record_video}")
            video_obj = (page.video if page else None) if record_video else None
            page.close()
            context.close()
            logger.debug(f"[执行器] 浏览器上下文已关闭: execution_id={execution_id}")
            if video_obj:
                try:
                    dest = os.path.abspath(os.path.join(video_dir, "recording.webm"))
                    # Windows 上 save_as 有已知 bug，使用 path()+move；其他平台可尝试 save_as
                    saved = False
                    if os.name != "nt":
                        try:
                            video_obj.save_as(dest)
                            saved = os.path.isfile(dest)
                        except Exception as e:
                            logger.debug(f"[执行器] save_as 失败，回退 path+move: {e}")
                    if not saved:
                        src = video_obj.path()
                        max_wait = 15
                        for _ in range(int(max_wait / 0.5)):
                            if os.path.isfile(str(src)):
                                shutil.move(str(src), dest)
                                saved = True
                                break
                            time.sleep(0.5)
                    if saved and os.path.isfile(dest):
                        record.video_url = f"/static/executions/{execution_id}/recording.webm"
                        logger.info(f"[执行器] 视频已保存: execution_id={execution_id}, url={record.video_url}")
                    else:
                        logger.warning(
                            f"[执行器] 录屏文件不存在或超时: execution_id={execution_id}, dest={dest}"
                        )
                except Exception as e:
                    logger.warning(f"[执行器] 保存视频失败: execution_id={execution_id}, error={e}")
                    current_app.logger.warning("Save execution video failed: %s", e)
        
        logger.info(f"[执行器] 所有步骤执行完成: execution_id={execution_id}, total_steps={len(steps)}")
        _add_log(len(steps) + 1, "INFO", "全部步骤执行完成", tool="end")
        record.status = "passed"
        # WebSocket: emit execution passed
        _emit_ws_execution_status(str(execution_id), "passed")
        logger.info(f"[执行器] 执行成功: execution_id={execution_id}")
    except Exception as e:
        logger.error(f"[执行器] 执行流程异常: execution_id={execution_id}, error={e}", exc_info=True)
        current_app.logger.exception("Execution failed")
        record.status = "failed"
        record.error_message = str(e)
        # WebSocket: emit execution failed
        _emit_ws_execution_status(str(execution_id), "failed", str(e))
    finally:
        record.end_time = record.end_time or datetime.utcnow()
        record.screenshots = screenshots
        db.session.commit()
        logger.info(f"[执行器] 执行结束: execution_id={execution_id}, status={record.status}, duration={(record.end_time - record.start_time).total_seconds() if record.start_time and record.end_time else 0}s")
