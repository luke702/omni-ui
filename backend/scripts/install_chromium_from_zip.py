"""从项目内的 chromium-win64.zip 安装 Chromium 到 Playwright 浏览器目录，免去在线下载。
用法（在 backend 目录下）：
  python scripts/install_chromium_from_zip.py
  python scripts/install_chromium_from_zip.py path/to/chromium-win64.zip
"""
import os
import sys
import zipfile
import shutil
import tempfile

# 与 playwright 1.40 对应的 Chromium 构建号（与 Executable doesn't exist at ... chromium-1091 一致）
CHROMIUM_BUILD = "1148"

def get_playwright_browsers_dir(project_root):
    """优先使用项目内 .playwright-browsers，便于离线安装后无需设置环境变量。"""
    path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if path and os.path.isdir(path):
        return os.path.normpath(path)
    # 默认安装到项目根目录 .playwright-browsers，与 app.utils.playwright_browser 一致
    project_browsers = os.path.join(project_root, ".playwright-browsers")
    return os.path.normpath(project_browsers)


def find_zip(project_root):
    candidates = [
        os.path.join(project_root, "chromium-win64.zip"),
        os.path.join(project_root, "backend", "chromium-win64.zip"),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.dirname(script_dir)
    project_root = os.path.dirname(backend_dir)

    zip_path = None
    if len(sys.argv) > 1:
        zip_path = os.path.abspath(sys.argv[1])
        if not os.path.isfile(zip_path):
            print(f"ERROR: 文件不存在: {zip_path}")
            return 1
    else:
        zip_path = find_zip(project_root)
        if not zip_path:
            print("ERROR: 未找到 chromium-win64.zip，请放在项目根目录或 backend 目录，或传入路径：")
            print("  python scripts/install_chromium_from_zip.py <path/to/chromium-win64.zip>")
            return 1

    browsers_dir = get_playwright_browsers_dir(project_root)
    dest_dir = os.path.join(browsers_dir, f"chromium-{CHROMIUM_BUILD}")
    chrome_exe = os.path.join(dest_dir, "chrome-win", "chrome.exe")

    if os.path.isfile(chrome_exe):
        print(f"Chromium 已存在: {chrome_exe}")
        print("若需重装，请先删除目录:", dest_dir)
        return 0

    print(f"使用 zip: {zip_path}")
    print(f"目标目录: {dest_dir}")
    os.makedirs(browsers_dir, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as z:
        names = z.namelist()
        if not names:
            print("ERROR: zip 为空")
            return 1
        first = names[0].split("/")[0].split("\\")[0]
        if first == f"chromium-{CHROMIUM_BUILD}":
            # zip 根目录为 chromium-1091，解压到 browsers_dir 上一层会得到 browsers_dir/chromium-1091
            extract_root = os.path.dirname(dest_dir)
            print("解压（zip 根为 chromium-1091）...")
            z.extractall(extract_root)
        elif first == "chrome-win":
            # zip 根目录为 chrome-win，解压到 dest_dir
            print("解压（zip 根为 chrome-win）...")
            z.extractall(dest_dir)
        else:
            # 其他结构：解压到临时目录，再把 chrome-win 或唯一顶层目录移到 dest_dir
            with tempfile.TemporaryDirectory() as tmp:
                z.extractall(tmp)
                entries = [e for e in os.listdir(tmp) if not e.startswith(".")]
                if len(entries) == 1 and os.path.isdir(os.path.join(tmp, entries[0])):
                    shutil.move(os.path.join(tmp, entries[0]), dest_dir)
                else:
                    os.makedirs(dest_dir, exist_ok=True)
                    for e in entries:
                        shutil.move(os.path.join(tmp, e), os.path.join(dest_dir, e))

    if not os.path.isfile(chrome_exe):
        print("ERROR: 解压后未找到 chrome.exe，请确认 zip 为 Playwright 官方 chromium-win64.zip")
        return 1
    print("OK: Chromium 已安装到", chrome_exe)
    return 0


if __name__ == "__main__":
    sys.exit(main())
