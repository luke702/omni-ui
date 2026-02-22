"""Celery task: run test case execution."""
import logging
from celery_worker import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=0)
def run_testcase(self, execution_id: str):
    """Async run test case. Browser from celery_worker."""
    from app import create_app
    from app.services.executor.executor import run_testcase_steps
    from app.services.screenshot import LocalScreenshotStore
    from app.extensions import db
    from app.models import ExecutionRecord
    from datetime import datetime
    import celery_worker

    logger.info(f"[Celery任务] 开始执行用例: execution_id={execution_id}")
    
    app = create_app()
    with app.app_context():
        browser = celery_worker.get_browser()
        if not browser:
            logger.error(f"[Celery任务] Playwright浏览器不可用: execution_id={execution_id}")
            rec = db.session.get(ExecutionRecord, execution_id)
            if rec:
                rec.status = "failed"
                rec.error_message = "Playwright browser not available"
                rec.end_time = datetime.utcnow()
                db.session.commit()
                logger.warning(f"[Celery任务] 执行记录已更新为失败状态: execution_id={execution_id}")
            return
        
        logger.debug(f"[Celery任务] Playwright浏览器已就绪: execution_id={execution_id}")
        store = LocalScreenshotStore()
        
        try:
            run_testcase_steps(execution_id, browser, lambda: store)
            logger.info(f"[Celery任务] 用例执行完成: execution_id={execution_id}")
        except Exception as e:
            logger.error(f"[Celery任务] 用例执行异常: execution_id={execution_id}, error={str(e)}", exc_info=True)
