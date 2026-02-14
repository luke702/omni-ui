"""Celery task: run test case execution."""
from celery_worker import celery_app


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

    app = create_app()
    with app.app_context():
        browser = celery_worker.get_browser()
        if not browser:
            rec = db.session.get(ExecutionRecord, execution_id)
            if rec:
                rec.status = "failed"
                rec.error_message = "Playwright browser not available"
                rec.end_time = datetime.utcnow()
                db.session.commit()
            return
        store = LocalScreenshotStore()
        run_testcase_steps(execution_id, browser, lambda: store)
