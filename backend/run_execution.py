"""Run a single execution inline (no Celery). Usage: python run_execution.py <execution_id>."""
import os
import sys

def main():
    if len(sys.argv) < 2:
        print("Usage: python run_execution.py <execution_id>", file=sys.stderr)
        sys.exit(1)
    execution_id = sys.argv[1].strip()

    # Ensure we run from backend and app is importable
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(backend_dir)
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    from app import create_app
    from app.services.executor.executor import run_testcase_steps
    from app.services.screenshot import LocalScreenshotStore
    from playwright.sync_api import sync_playwright

    app = create_app()
    with app.app_context():
        with sync_playwright() as p:
            headless = os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"
            browser = p.chromium.launch(headless=headless)
            try:
                store = LocalScreenshotStore()
                run_testcase_steps(execution_id, browser, lambda: store)
            finally:
                browser.close()


if __name__ == "__main__":
    main()
