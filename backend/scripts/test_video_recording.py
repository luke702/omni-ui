r"""最小化测试：Playwright 录屏是否正常生成视频文件。
用法（在 backend 目录下，需与启动应用相同环境，如 venv）：
  venv\Scripts\python scripts/test_video_recording.py
  venv\Scripts\python scripts/test_video_recording.py --visible   # 有界面模式
  venv\Scripts\python scripts/test_video_recording.py --firefox  # 用 Firefox 测试（不依赖 ffmpeg）
"""
import os
import sys
import time
import shutil

script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(script_dir)
os.chdir(backend_dir)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)


def _check_ffmpeg():
    """检测 Playwright 浏览器目录下的 ffmpeg（与 executor 一致）。"""
    base = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if not base or not os.path.isdir(base):
        base = os.path.normpath(os.path.join(
            os.environ.get("LOCALAPPDATA", ""), "ms-playwright"
        ))
    exe_name = "ffmpeg-win64.exe" if os.name == "nt" else "ffmpeg"
    if not base or not os.path.isdir(base):
        return False, base
    try:
        for name in os.listdir(base):
            if name.startswith("ffmpeg-"):
                path = os.path.join(base, name, exe_name)
                if os.path.isfile(path):
                    return True, path
    except OSError:
        pass
    return False, base


def main():
    print("=" * 60)
    print("Playwright 录屏测试")
    print("=" * 60)

    # 1. 浏览器路径（与 runner 一致，需在 app 环境下才能正确解析）
    pw_path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    print(f"1. PLAYWRIGHT_BROWSERS_PATH: {pw_path or '(未设置，使用默认 ms-playwright)'}")

    # 2. 检查 ffmpeg
    ok, path_or_base = _check_ffmpeg()
    print(f"2. ffmpeg: {'可用' if ok else '未找到'}")
    if ok:
        print(f"   路径: {path_or_base}")
        # 验证 ffmpeg 可执行
        import subprocess
        try:
            r = subprocess.run([path_or_base, "-version"], capture_output=True, timeout=5)
            if r.returncode == 0:
                print("   可执行: 是")
            else:
                print(f"   可执行: 异常 (exit {r.returncode})")
        except Exception as e:
            print(f"   可执行: 失败 ({e})")
    else:
        print(f"   检查目录: {path_or_base}")
        print("   -> 请运行: python scripts/install_ffmpeg_from_zip.py")
        return 1

    # 3. 录屏
    from playwright.sync_api import sync_playwright

    video_dir = os.path.join(backend_dir, "static", "executions", "_test_video")
    os.makedirs(video_dir, exist_ok=True)
    dest = os.path.abspath(os.path.join(video_dir, "recording.webm"))
    print(f"3. 录屏目录: {video_dir}")
    print(f"   目标文件: {dest}")

    # 默认 headless；传 --visible 可启用有界面模式；传 --firefox 用 Firefox（Chromium 录屏依赖 ffmpeg）
    headless = "--visible" not in sys.argv
    use_firefox = "--firefox" in sys.argv
    browser_name = "firefox" if use_firefox else "chromium"
    print(f"   浏览器: {browser_name} ({'headless' if headless else '有界面'})")

    with sync_playwright() as p:
        if use_firefox:
            browser = p.firefox.launch(headless=headless)
        else:
            browser = p.chromium.launch(headless=headless)
        try:
            context = browser.new_context(record_video_dir=video_dir)
            page = context.new_page()
            page.goto("about:blank")
            page.set_content("<h1>录屏测试</h1><p>等待 2 秒...</p>")
            time.sleep(2)

            video_obj = page.video
            print(f"4. page.video: {video_obj}")

            page.close()
            context.close()

            # 与 executor 相同的 path()+move 逻辑
            src = video_obj.path()
            print(f"5. video.path() = {src}")

            saved = False
            max_wait = 30  # 延长到 30 秒，某些环境下落盘较慢
            for i in range(int(max_wait / 0.5)):
                if os.path.isfile(str(src)):
                    shutil.move(str(src), dest)
                    saved = True
                    print(f"6. 文件已移动，等待 {i * 0.5}s")
                    break
                time.sleep(0.5)

            # 若 path() 指向的文件始终不存在，尝试 save_as 作为备选
            if not saved:
                try:
                    video_obj.save_as(dest)
                    if os.path.isfile(dest):
                        saved = True
                        print("6. save_as 成功")
                except Exception as e:
                    print(f"6. save_as 失败: {e}")

            if saved and os.path.isfile(dest):
                size = os.path.getsize(dest)
                print(f"7. 成功: recording.webm 已生成，大小 {size} 字节")
                if size == 0:
                    print("   警告: 文件为空，Chromium 未真正写入视频流。可尝试:")
                    print("     - playwright install   # 重新安装浏览器和 ffmpeg（保证版本匹配）")
                    print("     - 或 playwright install ffmpeg")
                print("=" * 60)
                return 0

            # 失败时列出目录内容
            print("6. 失败: 录屏文件未生成")
            if os.path.isdir(video_dir):
                contents = os.listdir(video_dir)
                print(f"   目录内容 ({len(contents)} 项):")
                for f in contents[:20]:
                    fp = os.path.join(video_dir, f)
                    sz = os.path.getsize(fp) if os.path.isfile(fp) else 0
                    print(f"     - {f} ({sz} bytes)")
            print("=" * 60)
            return 1
        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
