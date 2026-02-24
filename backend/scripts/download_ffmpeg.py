"""将 Playwright 使用的 ffmpeg 压缩包下载到项目中，便于离线安装。
用法（在 backend 目录下）：
  python scripts/download_ffmpeg.py
  python scripts/download_ffmpeg.py -o path/to/ffmpeg-win64.zip
下载后可在无网络环境运行：python scripts/install_ffmpeg_from_zip.py
"""
import os
import sys
import argparse

# 与 playwright 1.40 对应的 ffmpeg 构建号及下载地址
FFMPEG_BUILD = "1009"
FFMPEG_URL = f"https://playwright.azureedge.net/builds/ffmpeg/{FFMPEG_BUILD}/ffmpeg-win64.zip"


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.dirname(script_dir)
    project_root = os.path.dirname(backend_dir)
    default_out = os.path.join(backend_dir, "tools", "ffmpeg-win64.zip")

    parser = argparse.ArgumentParser(description="下载 ffmpeg-win64.zip 到项目，支持离线安装")
    parser.add_argument("-o", "--output", default=default_out, help=f"保存路径，默认 {default_out}")
    args = parser.parse_args()
    out_path = os.path.abspath(args.output)

    if os.path.isfile(out_path):
        print(f"文件已存在: {out_path}")
        print("若需重新下载请先删除或使用 -o 指定其它路径")
        return 0

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    print(f"下载: {FFMPEG_URL}")
    print(f"保存: {out_path}")

    try:
        from urllib.request import urlopen, Request
        req = Request(FFMPEG_URL, headers={"User-Agent": "omni-ui/1.0"})
        with urlopen(req, timeout=60) as resp:
            total = int(resp.headers.get("Content-Length", 0))
            read = 0
            chunk_size = 64 * 1024
            with open(out_path, "wb") as f:
                while True:
                    chunk = resp.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    read += len(chunk)
                    if total and total > 0:
                        pct = min(100, read * 100 // total)
                        print(f"\r  {read // 1024} KB / {total // 1024} KB ({pct}%)", end="", flush=True)
            print()
    except Exception as e:
        print(f"ERROR: 下载失败: {e}")
        if os.path.isfile(out_path):
            try:
                os.remove(out_path)
            except Exception:
                pass
        return 1

    size = os.path.getsize(out_path)
    print(f"OK: 已保存 {size // 1024} KB，离线安装请执行：")
    print(f"  python scripts/install_ffmpeg_from_zip.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
