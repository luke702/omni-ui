"""诊断 ffmpeg 与执行视频：检查 Playwright 的 ffmpeg 是否被正确检测，以及视频录制路径。
用法（在 backend 目录下）：
  python scripts/check_ffmpeg_and_video.py
"""
import os
import sys

# 确保 backend 在 path 中
script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(script_dir)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.chdir(backend_dir)


def main():
    print("=" * 60)
    print("1. 检查 Playwright ffmpeg 检测逻辑")
    print("=" * 60)

    # 复制 executor 中的检测逻辑
    candidates = []
    base = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if base:
        candidates.append(("PLAYWRIGHT_BROWSERS_PATH", os.path.normpath(base)))
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            p = os.path.normpath(os.path.join(local, "ms-playwright"))
            if not any(c[1] == p for c in candidates):
                candidates.append(("LOCALAPPDATA/ms-playwright", p))
        up = os.environ.get("USERPROFILE")
        if up:
            p = os.path.normpath(os.path.join(up, "AppData", "Local", "ms-playwright"))
            if not any(c[1] == p for c in candidates):
                candidates.append(("USERPROFILE/AppData/Local/ms-playwright", p))
        home = os.path.expanduser("~")
        if home:
            p = os.path.normpath(os.path.join(home, "AppData", "Local", "ms-playwright"))
            if not any(c[1] == p for c in candidates):
                candidates.append(("~AppData/Local/ms-playwright", p))
    else:
        candidates.append(("~/.cache/ms-playwright", os.path.expanduser("~/.cache/ms-playwright")))

    exe_name = "ffmpeg-win64.exe" if os.name == "nt" else "ffmpeg"
    found = False
    for label, base_path in candidates:
        if not base_path or not os.path.isdir(base_path):
            print(f"  [跳过] {label}: {base_path} (目录不存在)")
            continue
        try:
            for name in os.listdir(base_path):
                if name.startswith("ffmpeg-"):
                    path = os.path.join(base_path, name, exe_name)
                    exists = os.path.isfile(path)
                    status = "[OK] found" if exists else "[X] not found"
                    print(f"  [{status}] {label}/{name}/{exe_name}")
                    if exists:
                        print(f"        完整路径: {path}")
                        found = True
        except OSError as e:
            print(f"  [错误] {label}: {e}")

    if not found:
        print("\n  → 结论: 未检测到 Playwright 的 ffmpeg，执行时不会录制视频。")
        print("  解决: 运行 playwright install ffmpeg 或 python scripts/install_ffmpeg_from_zip.py")
    else:
        print("\n  → 结论: ffmpeg 已检测到，执行时应会录制视频。")

    print("\n" + "=" * 60)
    print("2. 检查系统 ffmpeg（PATH）")
    print("=" * 60)
    import shutil
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        print(f"  系统 PATH 中有 ffmpeg: {sys_ffmpeg}")
        print("  注意: 执行器使用的是 Playwright 自带的 ffmpeg，不是系统 PATH 中的。")
    else:
        print("  系统 PATH 中无 ffmpeg")

    print("\n" + "=" * 60)
    print("3. 检查视频存储目录")
    print("=" * 60)
    rel_base = "static/executions"
    base_dir = os.path.join(backend_dir, rel_base)
    print(f"  视频目录: {base_dir}")
    if os.path.isdir(base_dir):
        subdirs = [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
        print(f"  已有执行目录数: {len(subdirs)}")
        # 检查是否有 recording.webm
        webm_count = 0
        for d in subdirs[:20]:  # 只检查前 20 个
            p = os.path.join(base_dir, d, "recording.webm")
            if os.path.isfile(p):
                webm_count += 1
        if subdirs:
            full_webm = sum(1 for d in subdirs if os.path.isfile(os.path.join(base_dir, d, "recording.webm")))
            print(f"  含 recording.webm 的执行数: {full_webm}/{len(subdirs)}")
    else:
        print("  目录不存在（首次执行时会创建）")

    print("\n" + "=" * 60)
    print("4. 调用 executor 的 _playwright_ffmpeg_available()")
    print("=" * 60)
    try:
        from app.services.executor.executor import _playwright_ffmpeg_available
        ok = _playwright_ffmpeg_available()
        print(f"  结果: {'可用' if ok else '不可用'}")
    except Exception as e:
        print(f"  调用失败: {e}")

    print("\n完成。")


if __name__ == "__main__":
    main()
