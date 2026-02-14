"""Script recording service using Playwright.

This module provides functionality to record user interactions in a browser
and convert them into test steps.
"""
import asyncio
import threading
import uuid
from datetime import datetime
from typing import Dict, List, Optional
from playwright.async_api import async_playwright, Browser, Page


class RecordingSession:
    """Manages a single recording session."""

    def __init__(self, testcase_id: str, project_url: str):
        self.testcase_id = testcase_id
        self.project_url = project_url
        self.session_id = str(uuid.uuid4())
        self.status = "initializing"  # initializing, recording, stopped, error
        self.steps: List[Dict] = []
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self.start_time = datetime.utcnow()
        self.error_message: Optional[str] = None
        self._loop = None
        self._thread = None

    async def start(self):
        """Start the recording session."""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=False,
                args=['--start-maximized']
            )
            self.page = await self.browser.new_page(viewport={'width': 1920, 'height': 1080})

            # Inject event listeners
            await self._inject_listeners()

            # Navigate to project URL
            await self.page.goto(self.project_url)

            self.status = "recording"

            # Start polling for steps
            asyncio.create_task(self._poll_steps())

        except Exception as e:
            self.status = "error"
            self.error_message = str(e)
            raise

    async def _inject_listeners(self):
        """Inject JavaScript event listeners into the page."""
        await self.page.evaluate("""
            // Initialize recording storage
            window.__recordedSteps = [];
            window.__lastInputTime = {};

            // Helper function to generate selector
            function generateSelector(element) {
                // Priority: data-testid > id > name > placeholder > text > css
                if (element.dataset && element.dataset.testid) {
                    return `[data-testid="${element.dataset.testid}"]`;
                }
                if (element.id) {
                    return `#${element.id}`;
                }
                if (element.name) {
                    return `[name="${element.name}"]`;
                }
                if (element.placeholder) {
                    return `[placeholder="${element.placeholder}"]`;
                }

                // Try to use text content for buttons and links
                if (element.tagName === 'BUTTON' || element.tagName === 'A') {
                    const text = element.textContent.trim();
                    if (text && text.length < 50) {
                        return `${element.tagName.toLowerCase()}:has-text("${text}")`;
                    }
                }

                // Fallback to CSS selector
                let selector = element.tagName.toLowerCase();
                if (element.className) {
                    const classes = element.className.split(' ').filter(c => c && !c.startsWith('el-'));
                    if (classes.length > 0) {
                        selector += '.' + classes.join('.');
                    }
                }
                return selector;
            }

            // Listen for click events
            document.addEventListener('click', (e) => {
                const target = e.target;
                const selector = generateSelector(target);

                window.__recordedSteps.push({
                    action: 'click',
                    selector: selector,
                    value: null,
                    assertion: null,
                    ai_assertion: null,
                    timestamp: Date.now()
                });
            }, true);

            // Listen for input events (with debouncing)
            document.addEventListener('input', (e) => {
                const target = e.target;
                const selector = generateSelector(target);
                const value = target.value;
                const now = Date.now();

                // Debounce: only record if 500ms passed since last input on this element
                const key = selector;
                if (window.__lastInputTime[key] && now - window.__lastInputTime[key] < 500) {
                    // Update the last step's value instead of creating new one
                    const lastStep = window.__recordedSteps[window.__recordedSteps.length - 1];
                    if (lastStep && lastStep.action === 'fill' && lastStep.selector === selector) {
                        lastStep.value = value;
                        lastStep.timestamp = now;
                        window.__lastInputTime[key] = now;
                        return;
                    }
                }

                window.__lastInputTime[key] = now;
                window.__recordedSteps.push({
                    action: 'fill',
                    selector: selector,
                    value: value,
                    assertion: null,
                    ai_assertion: null,
                    timestamp: now
                });
            }, true);

            console.log('Recording listeners injected successfully');
        """)

    async def _poll_steps(self):
        """Poll for new steps from the browser."""
        while self.status == "recording":
            try:
                # Get and clear steps from browser
                new_steps = await self.page.evaluate("""
                    const steps = window.__recordedSteps || [];
                    window.__recordedSteps = [];
                    return steps;
                """)

                if new_steps:
                    self.steps.extend(new_steps)

                await asyncio.sleep(1)  # Poll every second

            except Exception as e:
                print(f"Error polling steps: {e}")
                break

    def get_steps(self) -> List[Dict]:
        """Get all recorded steps and clear the buffer."""
        steps = self.steps.copy()
        self.steps = []
        return steps

    async def stop(self):
        """Stop the recording session and close the browser."""
        self.status = "stopped"

        try:
            # Get any remaining steps
            if self.page:
                final_steps = await self.page.evaluate("""
                    const steps = window.__recordedSteps || [];
                    window.__recordedSteps = [];
                    return steps;
                """)
                if final_steps:
                    self.steps.extend(final_steps)

            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
        except Exception as e:
            print(f"Error stopping recording: {e}")


# Global session manager
_active_sessions: Dict[str, RecordingSession] = {}


def start_recording_session(testcase_id: str, project_url: str) -> str:
    """Start a new recording session in a background thread.

    Args:
        testcase_id: The test case ID
        project_url: The project URL to navigate to

    Returns:
        session_id: The session ID
    """
    # Check if there's already an active session for this testcase
    if testcase_id in _active_sessions:
        existing = _active_sessions[testcase_id]
        if existing.status in ["initializing", "recording"]:
            raise ValueError(f"Recording session already active for testcase {testcase_id}")

    session = RecordingSession(testcase_id, project_url)
    _active_sessions[testcase_id] = session

    def run_async():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        session._loop = loop
        try:
            loop.run_until_complete(session.start())
            # Keep the loop running
            loop.run_forever()
        except Exception as e:
            print(f"Recording session error: {e}")
            session.status = "error"
            session.error_message = str(e)
        finally:
            loop.close()

    thread = threading.Thread(target=run_async, daemon=True)
    session._thread = thread
    thread.start()

    return session.session_id


def get_recording_session(testcase_id: str) -> Optional[RecordingSession]:
    """Get the active recording session for a testcase."""
    return _active_sessions.get(testcase_id)


def get_recording_steps(testcase_id: str) -> List[Dict]:
    """Get recorded steps for a testcase."""
    session = _active_sessions.get(testcase_id)
    if not session:
        return []
    return session.get_steps()


def stop_recording_session(testcase_id: str) -> bool:
    """Stop the recording session for a testcase.

    Returns:
        True if session was stopped, False if no active session
    """
    session = _active_sessions.get(testcase_id)
    if not session:
        return False

    if session.status not in ["initializing", "recording"]:
        return False

    # Schedule stop in the session's event loop
    if session._loop:
        asyncio.run_coroutine_threadsafe(session.stop(), session._loop)

    return True
