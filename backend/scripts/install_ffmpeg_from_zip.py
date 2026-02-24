"""从项目内的 ffmpeg-win64.zip 安装 ffmpeg 到 Playwright 目录，供执行录屏使用。
Playwright 1.40 对应 ffmpeg 构建号 1009。
用法（在 backend 目录下）：
  python scripts/install_ffmpeg_from_zip.py
  python scripts/install_ffmpeg_from_zip.py path/to/ffmpeg-win64.zip
zip 可从以下地址下载后放入项目：https://playwright.azureedge.net/builds/ffmpeg/1009/ffmpeg-win64.zip
"""
import os
import sys
import zipfile
import shutil
import tempfile

# 与 playwright 1.40 对应的 ffmpeg 构建号
FFMPEG_BUILD = "1009"


def get_playwright_browsers_dir():
    path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if path:
        return path
    if sys.platform == "win32":
        return os.path.join(os.environ.get("LOCALAPPDATA", ""), "ms-playwright")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Caches/ms-playwright")
    return os.path.expanduser("~/.cache/ms-playwright")


def find_zip(project_root):
    candidates = [
        os.path.join(project_root, "ffmpeg-win64.zip"),
        os.path.join(project_root, "backend", "ffmpeg-win64.zip"),
        os.path.join(project_root, "backend", "tools", "ffmpeg-win64.zip"),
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
            print("ERROR: 未找到 ffmpeg-win64.zip，请放在项目根目录、backend 或 backend/tools 下，或传入路径：")
            print("  python scripts/install_ffmpeg_from_zip.py <path/to/ffmpeg-win64.zip>")
            print("下载地址: https://playwright.azureedge.net/builds/ffmpeg/1009/ffmpeg-win64.zip")
            return 1

    browsers_dir = get_playwright_browsers_dir()
    dest_dir = os.path.join(browsers_dir, f"ffmpeg-{FFMPEG_BUILD}")
    exe_name = "ffmpeg-win64.exe" if sys.platform == "win32" else "ffmpeg"
    ffmpeg_exe = os.path.join(dest_dir, exe_name)

    if os.path.isfile(ffmpeg_exe):
        print(f"ffmpeg 已存在: {ffmpeg_exe}")
        print("若需重装，请先删除目录:", dest_dir)
        return 0

    print(f"使用 zip: {zip_path}")
    print(f"目标目录: {dest_dir}")
    os.makedirs(browsers_dir, exist_ok=True)

    os.makedirs(dest_dir, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as z:
        names = z.namelist()
        if not names:
            print("ERROR: zip 为空")
            return 1
        with tempfile.TemporaryDirectory() as tmp:
            z.extractall(tmp)

            def find_exe(dir_path):
                for name in os.listdir(dir_path):
                    path = os.path.join(dir_path, name)
                    if os.path.isfile(path):
                        if name == "ffmpeg-win64.exe" or (sys.platform != "win32" and name == "ffmpeg"):
                            return path
                    elif os.path.isdir(path):
                        found = find_exe(path)
                        if found:
                            return found
                return None

            src_exe = find_exe(tmp)
            if src_exe:
                shutil.copy2(src_exe, ffmpeg_exe)
            else:
                first = names[0].split("/")[0].split("\\")[0].rstrip("/")
                if first == f"ffmpeg-{FFMPEG_BUILD}":
                    for item in os.listdir(tmp):
                        shutil.move(os.path.join(tmp, item), os.path.join(os.path.dirname(dest_dir), item))
                else:
                    for item in os.listdir(tmp):
                        shutil.move(os.path.join(tmp, item), os.path.join(dest_dir, item))

    if not os.path.isfile(ffmpeg_exe):
        print("ERROR: 解压后未找到", exe_name, "，请确认 zip 为 Playwright 官方 ffmpeg-win64.zip")
        return 1
    print("OK: ffmpeg 已安装到", ffmpeg_exe)
    return 0


if __name__ == "__main__":
    sys.exit(main())
