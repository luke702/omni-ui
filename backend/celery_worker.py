"""Celery worker with Playwright browser lifecycle."""
import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# 确保 backend 在 Python 路径中，以便 autodiscover 能 import app
_backend_dir = os.path.dirname(os.path.abspath(__file__))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from celery import Celery
from celery.signals import worker_process_init, worker_process_shutdown, worker_ready
from playwright.sync_api import sync_playwright

# 配置 Celery 日志系统
from app.utils.logging_config import setup_celery_logging
setup_celery_logging()

playwright = None
browser = None


def make_celery(app=None):
    """Create Celery app tied to Flask app config."""
    celery_app = Celery(
        "worker",
        broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1"),
        backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
    )
    if app:
        celery_app.conf.update(app.config)
    return celery_app


# Create Celery app without Flask context for worker process
celery_app = Celery(
    "worker",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1"),
)


def init_playwright_browser():
    """Initialize Playwright browser."""
    global playwright, browser
    if browser is None:
        headless = os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(headless=headless)
        print(f"[Playwright] Browser initialized (headless={headless})")


@worker_process_init.connect
def init_playwright(**kwargs):
    """Initialize on worker process start (for prefork/gevent pools)."""
    init_playwright_browser()


@worker_ready.connect
def init_playwright_on_ready(**kwargs):
    """Initialize on worker ready (for solo pool on Windows)."""
    init_playwright_browser()


@worker_process_shutdown.connect
def shutdown_playwright(**kwargs):
    global playwright, browser
    if browser:
        try:
            browser.close()
            print("[Playwright] Browser closed")
        except Exception:
            pass
        browser = None
    if playwright:
        try:
            playwright.stop()
        except Exception:
            pass
        playwright = None


celery_app.autodiscover_tasks(["app"])
# 显式导入任务模块，确保 run_testcase 在 worker 中注册（Windows spawn 子进程时 autodiscover 可能未加载子模块）
import app.tasks.execution  # noqa: F401


def get_browser():
    """Get the current browser instance."""
    return browser
