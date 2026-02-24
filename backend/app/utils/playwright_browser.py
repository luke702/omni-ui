"""Playwright 浏览器路径：优先使用项目内 .playwright-browsers，避免「Executable doesn't exist」。
与 scripts/install_chromium_from_zip.py 使用相同构建号；安装脚本未设置 PLAYWRIGHT_BROWSERS_PATH 时
会安装到项目根目录 .playwright-browsers，此处会优先使用该路径。
"""
import os
import sys
import re



def _project_root():
    """backend/app/utils -> 项目根目录。"""
    this_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(os.path.dirname(this_dir)))


def _backend_dir():
    return os.path.dirname(_project_root())


def find_chromium_version(base_path: str) -> str | None:
    """在指定路径中查找 Chromium 版本号"""
    if not os.path.isdir(base_path):
        return None
    
    try:
        for item in os.listdir(base_path):
            if item.startswith("chromium-") and os.path.isdir(os.path.join(base_path, item)):
                # 提取版本号，例如从 "chromium-1091" 中提取 "1091"
                version_match = re.search(r'chromium-(\d+)', item)
                if version_match:
                    version = version_match.group(1)
                    # 检查该版本是否存在可执行文件
                    if sys.platform == "win32":
                        exe_path = os.path.join(base_path, f"chromium-{version}", "chrome-win", "chrome.exe")
                    else:
                        exe_path = os.path.join(base_path, f"chromium-{version}", "chrome")
                    
                    if os.path.isfile(exe_path):
                        return version
    except OSError:
        pass
    
    return None

def get_playwright_browsers_path() -> str:
    """返回 Playwright 浏览器根目录（用于 PLAYWRIGHT_BROWSERS_PATH）。
    优先级：环境变量 > 系统默认 > 项目内 .playwright-browsers（若存在可用 Chromium）。
    """
    env_path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "").strip()
    if env_path and os.path.isdir(env_path):
        return os.path.normpath(env_path)

    # 首先检查系统默认路径
    if sys.platform == "win32":
        system_path = os.path.normpath(
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "ms-playwright")
        )
    elif sys.platform == "darwin":
        system_path = os.path.normpath(os.path.expanduser("~/Library/Caches/ms-playwright"))
    else:
        system_path = os.path.normpath(os.path.expanduser("~/.cache/ms-playwright"))
    
    # 查找系统目录中存在的版本
    if os.path.isdir(system_path):
        # 检查系统路径中是否有 Chromium
        chromium_version = find_chromium_version(system_path)
        if chromium_version:
            return system_path
        # 检查系统路径中是否有 FFmpeg
        try:
            if any(name.startswith("ffmpeg-") for name in os.listdir(system_path) if os.path.isdir(os.path.join(system_path, name))):
                return system_path
        except OSError:
            pass  # 忽略无法读取目录的情况

    # 然后检查项目目录
    project_root = _project_root()
    backend_dir = _backend_dir()
    for base in (
        os.path.join(project_root, ".playwright-browsers"),
        os.path.join(backend_dir, ".playwright-browsers"),
    ):
        if not os.path.isdir(base):
            continue
        # 查找项目目录中存在的 Chromium 版本
        version = find_chromium_version(base)
        if version:
            return os.path.normpath(base)

    # 如果都没找到，返回系统默认路径
    return system_path


def ensure_playwright_browsers_path() -> None:
    """在启动 Playwright 前调用：确保 PLAYWRIGHT_BROWSERS_PATH 指向实际有 Chromium 的目录。"""
    if not os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = get_playwright_browsers_path()


def chromium_executable_path() -> str | None:
    """当前配置下 Chromium 可执行文件路径，不存在则返回 None。"""
    base = get_playwright_browsers_path()
    # 查找基础路径中存在的 Chromium 版本
    version = find_chromium_version(base)
    if version:
        if sys.platform == "win32":
            exe = os.path.join(base, f"chromium-{version}", "chrome-win", "chrome.exe")
        else:
            exe = os.path.join(base, f"chromium-{version}", "chrome")
        return exe if os.path.isfile(exe) else None
    return None


def is_chromium_available() -> bool:
    """Chromium 是否已安装（当前路径下）。"""
    return chromium_executable_path() is not None
