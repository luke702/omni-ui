# 离线安装资源（可选）

可将 Playwright 依赖的 zip 放在本目录或项目根目录，用于离线环境安装。

| 文件 | 用途 | 获取方式 |
|------|------|----------|
| `chromium-win64.zip` | 浏览器（执行 Web 用例） | 手动下载，或 `playwright install chromium` 时查看下载链接 |
| `ffmpeg-win64.zip` | 录屏（执行过程录像） | **一键下载到本目录**：`python scripts/download_ffmpeg.py` |

**下载 ffmpeg 到项目（支持后续离线安装）：**

```bash
cd backend
python scripts/download_ffmpeg.py    # 下载到 backend/tools/ffmpeg-win64.zip
# 或指定路径：python scripts/download_ffmpeg.py -o path/to/ffmpeg-win64.zip
```

**离线环境安装（需先在有网络时下载好 zip，或从别处拷贝到项目）：**

```bash
cd backend
python scripts/install_chromium_from_zip.py   # 使用项目内 chromium-win64.zip
python scripts/install_ffmpeg_from_zip.py     # 使用项目内 ffmpeg-win64.zip（会查找根目录、backend、backend/tools）
```
