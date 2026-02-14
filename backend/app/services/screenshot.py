"""Screenshot storage abstraction (local implementation)."""
import os
import time
from abc import ABC, abstractmethod
from typing import Optional


class ScreenshotStore(ABC):
    """Abstract screenshot store."""

    @abstractmethod
    def save(self, execution_id: str, image_bytes: bytes, step_seq: int) -> str:
        """Save screenshot and return publicly accessible URL."""
        pass


class LocalScreenshotStore(ScreenshotStore):
    """Local filesystem screenshot store."""

    def save(self, execution_id: str, image_bytes: bytes, step_seq: int) -> str:
        """Save to static/executions/<execution_id>/step_<seq>_<ts>.png. Returns relative URL so frontend uses same origin (proxy works)."""
        from flask import current_app
        base_dir = current_app.config.get("SCREENSHOT_STORAGE_PATH", "static/executions")
        dir_path = os.path.join(base_dir, str(execution_id))
        os.makedirs(dir_path, exist_ok=True)
        filename = f"step_{step_seq}_{int(time.time())}.png"
        filepath = os.path.join(dir_path, filename)
        with open(filepath, "wb") as f:
            f.write(image_bytes)
        # 返回相对路径，前端用当前域名加载，避免硬编码端口导致 ERR_CONNECTION_REFUSED（如 Vite 代理到 5001 但原 URL 写 5000）
        return f"/static/executions/{execution_id}/{filename}"
