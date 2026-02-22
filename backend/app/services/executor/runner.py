"""启动用例执行：异步执行 UI 自动化，便于前端实时展示过程（日志与截图）。"""
import os
import uuid
import logging
import threading

from app.extensions import db
from app.models import ExecutionRecord, TestCase

logger = logging.getLogger(__name__)


def start_execution(testcase_id, org_id, execution_mode="traditional"):
    """
    按用例创建执行记录并异步启动 UI 自动化测试（后台线程执行，接口立即返回）。
    - testcase_id: 用例 UUID（已校验归属 org）
    - org_id: 当前组织 ID
    - execution_mode: "traditional" | "ai"，AI 模式下每步执行后会根据断言文本做 AI 评估再决定是否继续。
    返回 execution_id (str)。
    """
    logger.info(f"[执行启动] testcase_id={testcase_id}, org_id={org_id}, mode={execution_mode}")
    
    tc = db.session.get(TestCase, testcase_id)
    if not tc or str(tc.org_id) != str(org_id):
        logger.error(f"[执行启动] 用例不存在或无权限: testcase_id={testcase_id}, org_id={org_id}")
        return None
    
    logger.debug(f"[执行启动] 用例信息: name={tc.name}, steps={len(tc.steps or [])}, project_id={tc.project_id}")
    
    rec = ExecutionRecord(
        org_id=org_id,
        testcase_id=tc.id,
        status="pending",
        execution_mode=execution_mode or "traditional",
    )
    db.session.add(rec)
    db.session.commit()
    execution_id = str(rec.id)
    
    logger.info(f"[执行启动] 执行记录已创建: execution_id={execution_id}")

    def run_in_thread():
        try:
            logger.debug(f"[执行线程] 启动浏览器: execution_id={execution_id}")
            from app import create_app
            from app.services.executor.executor import run_testcase_steps
            from app.services.screenshot import LocalScreenshotStore
            from playwright.sync_api import sync_playwright
            app = create_app()
            with app.app_context():
                with sync_playwright() as p:
                    headless = os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"
                    browser = p.chromium.launch(headless=headless)
                    logger.info(f"[执行线程] 浏览器已启动(headless={headless}): execution_id={execution_id}")
                    try:
                        store = LocalScreenshotStore()
                        run_testcase_steps(execution_id, browser, lambda: store)
                        logger.info(f"[执行线程] 用例执行完成: execution_id={execution_id}")
                    finally:
                        browser.close()
                        logger.debug(f"[执行线程] 浏览器已关闭: execution_id={execution_id}")
        except Exception as e:
            logger.error(f"[执行线程] 执行异常: execution_id={execution_id}, error={str(e)}", exc_info=True)
            from app import create_app as _create_app
            from app.extensions import db as _db
            from app.models import ExecutionRecord as _ExecutionRecord
            from datetime import datetime
            app = _create_app()
            with app.app_context():
                app.logger.exception("Execution failed: %s", e)
                try:
                    rec_rel = _db.session.get(_ExecutionRecord, uuid.UUID(execution_id))
                    if rec_rel and rec_rel.status in ("pending", "running"):
                        rec_rel.status = "failed"
                        rec_rel.error_message = str(e)
                        rec_rel.end_time = datetime.utcnow()
                        _db.session.commit()
                        logger.warning(f"[执行线程] 执行状态已更新为失败: execution_id={execution_id}")
                except Exception:
                    _db.session.rollback()
                    logger.error(f"[执行线程] 更新失败状态时出错: execution_id={execution_id}", exc_info=True)

    threading.Thread(target=run_in_thread, args=(), daemon=True).start()
    logger.info(f"[执行启动] 后台线程已启动: execution_id={execution_id}")
    return execution_id
