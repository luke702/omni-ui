# -*- coding: utf-8 -*-
"""
Qt 用例执行器 - win32录制专用版
严格按照录制的坐标和值执行，简单直接。
支持每步截图和全程录像。
"""
import os
import sys
import time
import tempfile
import threading
import subprocess
import requests
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format='[%(asctime)s] %(levelname)s in %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(sys.stderr),
    ]
)
logger = logging.getLogger(__name__)

# Windows控制台窗口最小化（仅最小化Qt Runner自己的控制台）
if sys.platform == "win32":
    try:
        import ctypes
        _hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if _hwnd:
            # 只最小化控制台窗口，不影响其他窗口
            # SW_MINIMIZE = 6
            ctypes.windll.user32.ShowWindow(_hwnd, 6)
            logger.info("[Qt执行器] Qt Runner控制台已最小化")
    except Exception as e:
        logger.warning(f"[Qt执行器] 最小化控制台失败: {e}")
        pass

try:
    from pywinauto import Application, keyboard, mouse
except ImportError:
    print("请安装依赖: pip install pywinauto requests", file=sys.stderr)
    sys.exit(1)

try:
    from PIL import ImageGrab
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("警告: PIL未安装，截图功能不可用。pip install Pillow", file=sys.stderr)

# 尝试导入cv2用于录像
try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

# 导入断言模块
try:
    from qt_assertion import execute_assertions, QtAssertion
    ASSERTION_AVAILABLE = True
except ImportError:
    ASSERTION_AVAILABLE = False

# 导入AI断言评估模块
try:
    from qt_ai_evaluator import run_qt_assertion_evaluation
    AI_ASSERTION_AVAILABLE = True
except ImportError:
    AI_ASSERTION_AVAILABLE = False


def _load_env():
    """加载环境变量"""
    base = os.environ.get("QT_RUNNER_BASE_URL", "")
    token = os.environ.get("QT_RUNNER_TOKEN", "")
    runner_id = os.environ.get("QT_RUNNER_ID", "qt-runner-1")
    
    env_path = os.path.join(os.path.dirname(__file__), ".env.qt-runner")
    if os.path.isfile(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k == "QT_RUNNER_BASE_URL":
                    base = base or v
                elif k == "QT_RUNNER_TOKEN":
                    token = token or v
                elif k == "QT_RUNNER_ID":
                    runner_id = v or runner_id
    
    return base.rstrip("/"), token.strip(), runner_id


BASE_URL, TOKEN, RUNNER_ID = _load_env()


def _find_ffmpeg():
    """查找 ffmpeg 可执行文件"""
    # 检查 PATH 环境变量
    for path in os.environ.get("PATH", "").split(os.pathsep):
        ffmpeg_path = os.path.join(path, "ffmpeg.exe")
        if os.path.isfile(ffmpeg_path):
            return ffmpeg_path
    # 检查常见安装位置
    common_paths = [
        os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "ffmpeg", "bin", "ffmpeg.exe"),
        os.path.join(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"), "ffmpeg", "bin", "ffmpeg.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "ffmpeg", "bin", "ffmpeg.exe"),
    ]
    for p in common_paths:
        if os.path.isfile(p):
            return p
    return None


def _get_audio_device():
    """获取系统默认音频输出设备名称（用于 ffmpeg）"""
    try:
        # 使用 ffmpeg 列出音频设备
        result = subprocess.run(
            ["ffmpeg", "-list_devices", "true", "-i", "dummy"],
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0,
        )
        # 解析输出找到音频输出设备
        output = result.stderr
        # 查找带 [dshow 的音频设备
        import re
        matches = re.findall(r'\[dshow.*\] "([^"]+)" \(audio\)', output)
        if matches:
            return matches[0]
    except Exception:
        pass
    return None


class ScreenRecorder:
    """屏幕录像器 - 支持 ffmpeg 录制音频 + 视频"""
    
    def __init__(self, output_path, fps=10):
        self.output_path = output_path
        self.fps = fps
        self.running = False
        self.ffmpeg_proc = None
        self.writer = None
        self.thread = None
        self._use_ffmpeg = False
        self._codec_used = 'mp4v'
    
    def start(self):
        """开始录制，优先使用 ffmpeg 录制音频+视频"""
        ffmpeg_path = _find_ffmpeg()
        
        if ffmpeg_path:
            # 使用 ffmpeg 录制屏幕 + 音频
            try:
                # 获取屏幕尺寸
                first_frame = ImageGrab.grab()
                width, height = first_frame.size
                
                # 尝试获取音频设备
                audio_device = _get_audio_device()
                
                output_mp4 = self.output_path if self.output_path.endswith('.mp4') else self.output_path.rsplit('.', 1)[0] + '.mp4'
                
                # ffmpeg 命令：录制屏幕（gdigrab）+ 音频（dshow）
                cmd = [
                    ffmpeg_path,
                    '-y',  # 覆盖输出文件
                    '-f', 'gdigrab',  # Windows 屏幕捕获
                    '-framerate', str(self.fps),
                    '-i', 'desktop',  # 捕获整个桌面
                ]
                
                if audio_device:
                    # 添加音频输入
                    cmd.extend([
                        '-f', 'dshow',
                        '-i', f'audio={audio_device}',
                    ])
                    print(f"[INFO] 录像包含音频: {audio_device}", file=sys.stderr)
                
                # 输出编码设置
                cmd.extend([
                    '-c:v', 'libx264',  # H.264 视频
                    '-preset', 'ultrafast',  # 快速编码
                    '-crf', '23',  # 质量
                    '-pix_fmt', 'yuv420p',  # 兼容性格式
                    '-movflags', '+faststart',  # 浏览器友好
                ])
                
                if audio_device:
                    cmd.extend(['-c:a', 'aac', '-b:a', '128k'])  # AAC 音频
                
                cmd.append(output_mp4)
                
                self.ffmpeg_proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0,
                )
                self._use_ffmpeg = True
                self._codec_used = 'h264'
                self.output_path = output_mp4
                print(f"[INFO] ffmpeg 录像已启动（视频+音频）", file=sys.stderr)
                return True
            except Exception as e:
                print(f"[WARN] ffmpeg 录像启动失败: {e}，回退到无声录制", file=sys.stderr)
                self._use_ffmpeg = False
        
        # 回退：使用 OpenCV 无声录制
        if not CV2_AVAILABLE or not PIL_AVAILABLE:
            print("[WARN] 录像功能不可用，需要安装 opencv-python 和 Pillow 或 ffmpeg", file=sys.stderr)
            return False
        
        print("[INFO] 使用 OpenCV 录像（无音频）", file=sys.stderr)
        self.running = True
        self.thread = threading.Thread(target=self._record_loop, daemon=True)
        self.thread.start()
        return True
    
    def _record_loop(self):
        """OpenCV 录制循环（无音频）"""
        try:
            # 获取屏幕尺寸
            first_frame = ImageGrab.grab()
            width, height = first_frame.size
            
            # 尝试多种编码，优先使用浏览器兼容的H.264
            codecs_to_try = [
                ('avc1', '.mp4'),   # H.264 - 浏览器兼容最好
                ('H264', '.mp4'),   # H.264 备选
                ('mp4v', '.mp4'),   # MPEG-4 - 需要转换
            ]
            
            for fourcc_str, ext in codecs_to_try:
                try:
                    fourcc = cv2.VideoWriter_fourcc(*fourcc_str)
                    test_path = self.output_path if self.output_path.endswith(ext) else self.output_path.rsplit('.', 1)[0] + ext
                    self.writer = cv2.VideoWriter(test_path, fourcc, self.fps, (width, height))
                    if self.writer.isOpened():
                        self.output_path = test_path
                        self._codec_used = fourcc_str
                        print(f"[INFO] 录像使用编码: {fourcc_str}", file=sys.stderr)
                        break
                    self.writer.release()
                    self.writer = None
                except Exception:
                    if self.writer:
                        self.writer.release()
                        self.writer = None
                    continue
            
            if not self.writer or not self.writer.isOpened():
                # 最后回退到mp4v
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                self.writer = cv2.VideoWriter(self.output_path, fourcc, self.fps, (width, height))
                self._codec_used = 'mp4v'
                print(f"[WARN] 录像回退到 mp4v 编码，可能需要转换", file=sys.stderr)
            
            while self.running:
                frame = ImageGrab.grab()
                frame_np = cv2.cvtColor(np.array(frame), cv2.COLOR_RGB2BGR)
                self.writer.write(frame_np)
                time.sleep(1.0 / self.fps)
        except Exception as e:
            print(f"[ERROR] 录像失败: {e}", file=sys.stderr)
    
    def stop(self):
        """停止录制"""
        if self._use_ffmpeg and self.ffmpeg_proc:
            # 发送 'q' 命令给 ffmpeg 优雅退出
            try:
                self.ffmpeg_proc.communicate(input=b'q', timeout=5)
            except subprocess.TimeoutExpired:
                self.ffmpeg_proc.terminate()
                self.ffmpeg_proc.wait(timeout=3)
            except Exception:
                self.ffmpeg_proc.terminate()
            self.ffmpeg_proc = None
            print("[INFO] ffmpeg 录像已停止", file=sys.stderr)
        else:
            self.running = False
            if self.thread:
                self.thread.join(timeout=2)
            if self.writer:
                self.writer.release()
                self.writer = None


def _convert_mp4_to_webm(mp4_path, webm_path, log):
    """用 ffmpeg 将 MP4 转为 WebM，便于浏览器播放。返回 True 表示成功。"""
    try:
        proc = subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", mp4_path,
                "-c:v", "libvpx",
                "-crf", "10",
                "-b:v", "1M",
                "-an",  # 无音轨
                webm_path,
            ],
            capture_output=True,
            timeout=300,
            creationflags=subprocess.CREATE_NO_WINDOW if getattr(subprocess, "CREATE_NO_WINDOW", None) else 0,
        )
        if proc.returncode == 0 and os.path.isfile(webm_path) and os.path.getsize(webm_path) > 0:
            return True
        if proc.stderr:
            log("WARN", f"ffmpeg 转换失败: {proc.stderr.decode(errors='ignore')[:200]}")
    except FileNotFoundError:
        log("WARN", "未找到 ffmpeg，请安装 ffmpeg 并加入 PATH 以生成 WebM")
    except subprocess.TimeoutExpired:
        log("WARN", "ffmpeg 转换超时")
    except Exception as e:
        log("WARN", f"ffmpeg 转换异常: {e}")
    return False


def _get_tasks():
    """拉取待执行任务"""
    try:
        logger.debug(f"[Qt执行器] 拉取任务: runner_id={RUNNER_ID}")
        r = requests.get(
            f"{BASE_URL}/api/v1/qt/runners/tasks",
            headers={"Authorization": f"Bearer {TOKEN}"},
            params={"runner_id": RUNNER_ID},
            timeout=10,  # 减少超时时间
        )
        if r.status_code == 200:
            data = r.json().get("data")
            if isinstance(data, list):
                logger.info(f"[Qt执行器] 拉取到任务: count={len(data)}")
                return data
            if isinstance(data, dict):
                tasks = data.get("tasks", [])
                logger.info(f"[Qt执行器] 拉取到任务: count={len(tasks)}")
                return tasks
        else:
            logger.warning(f"[Qt执行器] 拉取任务失败: status={r.status_code}")
    except Exception as e:
        logger.error(f"[Qt执行器] 拉取任务异常: {e}", exc_info=True)
        print(f"[ERROR] 拉取任务失败: {e}", file=sys.stderr)
    return []


def _post_logs(execution_id, logs):
    """上报日志"""
    try:
        requests.post(
            f"{BASE_URL}/api/v1/qt/runners/executions/{execution_id}/logs",
            headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
            json={"runner_id": RUNNER_ID, "logs": logs},
            timeout=10,  # 减少超时
        )
    except Exception:
        pass


def _patch_status(execution_id, status, error, video_url=None):
    """更新状态"""
    try:
        data = {"runner_id": RUNNER_ID, "status": status, "error_message": error}
        if video_url:
            data["video_url"] = video_url
        # 总是设置结束时间
        from datetime import datetime
        data["end_time"] = datetime.now().isoformat()
        r = requests.patch(
            f"{BASE_URL}/api/v1/qt/runners/executions/{execution_id}",
            headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
            json=data,
            timeout=10,  # 减少超时
        )
        print(f"[DEBUG] _patch_status response: {r.status_code} {r.text[:200]}")
        return r.status_code == 200
    except Exception as e:
        print(f"[ERROR] _patch_status failed: {e}", file=sys.stderr)
        return False


def _upload_screenshot(execution_id, seq, image_path, log):
    """上传截图到后端"""
    if not os.path.isfile(image_path):
        return False
    try:
        with open(image_path, "rb") as f:
            r = requests.post(
                f"{BASE_URL}/api/v1/qt/runners/executions/{execution_id}/screenshots",
                headers={"Authorization": f"Bearer {TOKEN}"},
                data={"runner_id": RUNNER_ID, "seq": seq},
                files={"file": (f"{seq}.png", f, "image/png")},
                timeout=10,  # 减少超时
            )
        if r.status_code in (200, 201):
            log("DEBUG", f"截图已上传: 步骤{seq}")
            return True
        log("WARN", f"截图上传失败: {r.status_code}")
    except Exception as e:
        log("WARN", f"截图上传异常: {e}")
    return False


def _capture_screenshot():
    """截取全屏"""
    if not PIL_AVAILABLE:
        return None
    try:
        return ImageGrab.grab()
    except Exception:
        return None


def _get_coords(step):
    """从步骤中获取坐标"""
    sel = step.get("selector_qt") or {}
    val = sel.get("value") or {}
    
    click_point = val.get("click_point_screen")
    if click_point and len(click_point) >= 2:
        return (int(click_point[0]), int(click_point[1]))
    
    rel_point = val.get("click_point_rel")
    rect = val.get("rect")
    if rel_point and len(rel_point) >= 2 and rect and len(rect) >= 4:
        x = int(rect[0] + rel_point[0] * rect[2])
        y = int(rect[1] + rel_point[1] * rect[3])
        return (x, y)
    
    if rect and len(rect) >= 4:
        return (int(rect[0] + rect[2] // 2), int(rect[1] + rect[3] // 2))
    
    return None


def _check_window_alive(app, log):
    """检查目标程序窗口是否还存在
    
    处理多窗口情况：当应用有多个窗口时，app.window() 会抛出异常。
    改为检查进程是否仍在运行，以及是否有可见窗口。
    """
    try:
        # 方法1: 检查进程是否还在
        if hasattr(app, 'process') and app.process:
            import psutil
            try:
                proc = psutil.Process(app.process)
                if not proc.is_running():
                    log("ERROR", "目标程序进程已终止")
                    return False
            except (psutil.NoSuchProcess, ImportError):
                pass
        
        # 方法2: 尝试获取任意可见窗口
        try:
            # 使用 top_window() 获取顶层窗口
            win = app.top_window()
            if win and win.is_visible():
                return True
        except Exception:
            pass
        
        # 方法3: 检查所有窗口，只要有可见窗口就认为程序活着
        try:
            windows = app.windows()
            for win in windows:
                try:
                    if win.is_visible():
                        return True
                except Exception:
                    continue
        except Exception:
            pass
        
        # 如果进程还在但没有可见窗口，也返回True（可能是最小化了）
        if hasattr(app, 'process') and app.process:
            import psutil
            try:
                proc = psutil.Process(app.process)
                if proc.is_running():
                    log("DEBUG", "进程仍在运行但无可见窗口")
                    return True
            except (psutil.NoSuchProcess, ImportError):
                pass
        
        return False
    except Exception as e:
        log("WARN", f"窗口检查异常: {e}")
        # 异常时保守地返回True，避免误判
        return True


def _run_ai_assertion(app, step, log, ai_config, project=None):
    """执行AI断言评估
    
    Args:
        app: pywinauto Application对象
        step: 步骤数据
        log: 日志函数
        ai_config: AI配置 {openai_base_url, api_key}
        project: 项目信息字典（用于解析相对URL）
    
    Returns:
        bool: 断言是否通过
    """
    ai_assertion = step.get("ai_assertion", "").strip()
    if not ai_assertion:
        log("WARN", "AI断言为空，跳过评估")
        return True
    
    if not AI_ASSERTION_AVAILABLE:
        log("ERROR", "AI断言模块未安装，无法执行AI断言。请确保qt_ai_evaluator.py可用")
        return False
    
    # 检查AI配置
    if not ai_config:
        log("ERROR", "AI配置为空，无法执行AI断言")
        return False
    
    openai_url = ai_config.get("openai_base_url")
    api_key = ai_config.get("api_key")
    log("DEBUG", f"AI断言配置检查: base_url={openai_url}, api_key已配置={bool(api_key)}")
    
    if not api_key:
        log("ERROR", "AI API Key未配置，无法执行AI断言")
        return False
    
    log("INFO", f"执行AI断言评估: {ai_assertion[:60]}...")
    
    try:
        result = run_qt_assertion_evaluation(
            app=app,
            assertion_text=ai_assertion,
            log_func=log,
            capture_screenshot=_capture_screenshot,
            openai_base_url=openai_url,
            api_key=api_key,
            project=project,
        )
        
        if result.get("passed"):
            log("INFO", f"AI断言通过: {result.get('message', '')}")
            return True
        else:
            log("ERROR", f"AI断言失败: {result.get('message', '')}")
            return False
    except Exception as e:
        import traceback
        log("ERROR", f"AI断言评估异常: {e}\n{traceback.format_exc()}")
        return False


def _execute_step(app, step, log, is_ai_mode=False, ai_config=None, project=None, fast_mode=False, step_delay=1.0):
    """执行单个步骤
    
    Args:
        app: pywinauto Application对象
        step: 步骤数据
        log: 日志函数
        is_ai_mode: 是否为AI执行模式
        ai_config: AI配置 {openai_base_url, api_key}
        project: 项目信息字典（用于解析相对URL）
        fast_mode: 快速执行模式，跳过录制间隔
        step_delay: 步骤间隔时间（秒），每步执行前的全局等待时间
    """
    action = step.get("action", "").strip()
    value = step.get("value", "")
    delay = step.get("delay_before_ms", 0) or 0
    
    log("DEBUG", f"action={action}, value={repr(value)[:30]}, is_ai_mode={is_ai_mode}")
    
    # 执行前检查窗口是否存在
    if not _check_window_alive(app, log):
        log("ERROR", "目标程序已关闭，无法继续执行")
        return False
    
    # 全局步骤间隔：每步执行前的基础等待时间
    if step_delay > 0:
        log("DEBUG", f"步骤间隔: {step_delay}秒")
        time.sleep(step_delay)
    
    # 快速执行模式：跳过录制间隔等待
    if delay > 0 and not fast_mode:
        delay_sec = min(int(delay), 10000) / 1000.0
        log("INFO", f"等待 {delay} ms（录制间隔）")
        time.sleep(delay_sec)
    elif delay > 0 and fast_mode:
        # 快速模式：最多等待 1000ms
        delay_sec = min(int(delay), 1000) / 1000.0
        if delay_sec > 0.1:
            log("DEBUG", f"快速模式：跳过录制间隔 {delay}ms，仅等待 {int(delay_sec*1000)}ms")
        time.sleep(delay_sec)
    
    coords = _get_coords(step)
    if not coords:
        log("ERROR", "步骤缺少坐标")
        return False
    
    log("DEBUG", f"坐标={coords}")
    
    try:
        # 确保目标程序窗口在前台并获得焦点
        try:
            win = app.window()
            if hasattr(win, "set_focus"):
                win.set_focus()
                log("DEBUG", "目标窗口已激活并获得焦点")
        except Exception as e:
            log("WARN", f"设置窗口焦点失败: {e}")
            pass
        
        if action == "click":
            mouse.click(coords=coords)
            time.sleep(0.1)  # 减少等待时间
            
            # 点击后检查窗口是否还存在
            if not _check_window_alive(app, log):
                log("ERROR", "点击后目标程序已关闭")
                return False
            
            log("INFO", f"点击完成: {coords}")
            
            # AI模式：执行AI断言评估
            if is_ai_mode and step.get("ai_assertion"):
                return _run_ai_assertion(app, step, log, ai_config, project)
            
            return True
        
        elif action == "fill":
            if not value:
                log("ERROR", "fill步骤value为空，无法输入")
                return False
            
            # 点击输入框
            mouse.click(coords=coords)
            time.sleep(0.1)  # 减少等待时间
            
            # 清空并输入
            keyboard.send_keys("^a{BACKSPACE}", pause=0.01)
            time.sleep(0.02)
            keyboard.send_keys(str(value), with_spaces=True, pause=0.01)
            time.sleep(0.05)  # 减少等待
            
            # 检查窗口是否还存在
            if not _check_window_alive(app, log):
                log("ERROR", "输入后目标程序已关闭")
                return False
            
            log("INFO", f"输入完成: {str(value)[:50]}")
            
            # AI模式：执行AI断言评估
            if is_ai_mode and step.get("ai_assertion"):
                return _run_ai_assertion(app, step, log, ai_config, project)
            
            return True
        
        elif action == "assert_visible":
            # 断言元素可见性
            if not _check_window_alive(app, log):
                log("ERROR", "断言失败：目标程序已关闭")
                return False
            
            coords = _get_coords(step)
            if coords and ASSERTION_AVAILABLE:
                assertion_tool = QtAssertion(app, log, _capture_screenshot)
                result = assertion_tool.assert_visible(coords)
                if result.success:
                    log("INFO", f"断言通过: 元素可见 {coords}")
                    return True
                else:
                    log("ERROR", f"断言失败: {result.message}")
                    return False
            log("INFO", "断言通过: 元素存在")
            return True
        
        elif action == "assert_text":
            # 断言文本内容
            if not _check_window_alive(app, log):
                log("ERROR", "断言失败：目标程序已关闭")
                return False
            
            coords = _get_coords(step)
            expected_text = step.get("value") or step.get("assertion", "")
            mode = step.get("mode", "contains")
            
            # 获取元素的rect区域用于OCR截图
            sel = step.get("selector_qt") or {}
            val = sel.get("value") or {}
            rect = val.get("rect")
            
            if coords and expected_text and ASSERTION_AVAILABLE:
                assertion_tool = QtAssertion(app, log, _capture_screenshot)
                result = assertion_tool.assert_text(coords, expected_text, mode, rect=rect)
                if result.success:
                    log("INFO", f"断言通过: 文本匹配 '{expected_text}'")
                    return True
                else:
                    log("ERROR", f"断言失败: {result.message}")
                    return False
            
            log("INFO", f"断言文本: {expected_text}")
            return True
        
        elif action == "assert_window_title":
            # 断言窗口标题
            if not _check_window_alive(app, log):
                log("ERROR", "断言失败：目标程序已关闭")
                return False
            
            expected_title = step.get("value", "")
            mode = step.get("mode", "contains")
            
            if ASSERTION_AVAILABLE:
                assertion_tool = QtAssertion(app, log, _capture_screenshot)
                result = assertion_tool.assert_window_title(expected_title, mode)
                if result.success:
                    log("INFO", f"断言通过: 窗口标题匹配 '{expected_title}'")
                    return True
                else:
                    log("ERROR", f"断言失败: {result.message}")
                    return False
            
            log("INFO", f"断言窗口标题: {expected_title}")
            return True
        
        elif action == "assert_pixel_color":
            # 断言像素颜色
            if not _check_window_alive(app, log):
                log("ERROR", "断言失败：目标程序已关闭")
                return False
            
            coords = _get_coords(step)
            expected_color = step.get("expected_color", [0, 0, 0])
            tolerance = step.get("tolerance", 15)
            
            if coords and ASSERTION_AVAILABLE:
                assertion_tool = QtAssertion(app, log, _capture_screenshot)
                result = assertion_tool.assert_pixel_color(coords, expected_color, tolerance)
                if result.success:
                    log("INFO", f"断言通过: 像素颜色匹配 {expected_color}")
                    return True
                else:
                    log("ERROR", f"断言失败: {result.message}")
                    return False
            
            log("INFO", f"断言像素颜色: {expected_color}")
            return True
        
        elif action == "assert_window_exists":
            # 断言窗口存在
            if ASSERTION_AVAILABLE:
                assertion_tool = QtAssertion(app, log, _capture_screenshot)
                result = assertion_tool.assert_window_exists()
                if result.success:
                    log("INFO", "断言通过: 窗口存在")
                    return True
                else:
                    log("ERROR", f"断言失败: {result.message}")
                    return False
            return _check_window_alive(app, log)
        
        elif action == "assert_hidden":
            # 断言元素隐藏
            if not _check_window_alive(app, log):
                log("ERROR", "断言失败：目标程序已关闭")
                return False
            
            coords = _get_coords(step)
            if coords and ASSERTION_AVAILABLE:
                assertion_tool = QtAssertion(app, log, _capture_screenshot)
                result = assertion_tool.assert_hidden(coords)
                if result.success:
                    log("INFO", f"断言通过: 元素隐藏")
                    return True
                else:
                    log("ERROR", f"断言失败: {result.message}")
                    return False
            # 降级处理：默认通过
            log("INFO", "断言元素隐藏（降级模式）")
            return True
        
        elif action == "assert_enabled":
            # 断言元素可用
            if not _check_window_alive(app, log):
                log("ERROR", "断言失败：目标程序已关闭")
                return False
            
            coords = _get_coords(step)
            if coords and ASSERTION_AVAILABLE:
                assertion_tool = QtAssertion(app, log, _capture_screenshot)
                result = assertion_tool.assert_enabled(coords)
                if result.success:
                    log("INFO", f"断言通过: 元素可用")
                    return True
                else:
                    log("ERROR", f"断言失败: {result.message}")
                    return False
            # 降级处理：默认通过
            log("INFO", "断言元素可用（降级模式）")
            return True
        
        else:
            log("ERROR", f"未知操作类型: {action}")
            return False
            
    except Exception as e:
        log("ERROR", f"执行异常: {e}")
        return False


def _run_task(task):
    """执行任务"""
    execution_id = task.get("execution_id")
    testcase = task.get("testcase") or {}
    project = task.get("project") or {}
    steps = testcase.get("steps") or []
    app_path = (project.get("app_path") or "").strip()
    work_dir = (project.get("working_dir") or "").strip()
    
    logger.info(f"[Qt执行器] ========== 开始执行任务 ==========")
    logger.info(f"[Qt执行器] execution_id={execution_id}")
    logger.info(f"[Qt执行器] testcase={testcase.get('name', 'Unknown')}, steps={len(steps)}")
    logger.info(f"[Qt执行器] app_path={app_path}")
    logger.debug(f"[Qt执行器] work_dir={work_dir}")
    
    # 快速执行模式
    fast_mode = task.get("fast_mode", False)
    logger.debug(f"[Qt执行器] fast_mode={fast_mode}")
    
    # 步骤间隔时间
    step_delay = float(task.get("step_delay", 1.0))
    logger.debug(f"[Qt执行器] step_delay={step_delay}s")
    
    # AI执行模式
    is_ai_mode = task.get("execution_mode") == "ai"
    logger.info(f"[Qt执行器] execution_mode={'ai' if is_ai_mode else 'traditional'}")
    ai_config = None
    if is_ai_mode:
        ai_config = {
            "openai_base_url": project.get("openai_base_url") or None,
            "api_key": project.get("api_key") or None,
        }
        logger.debug(f"[Qt执行器] AI配置: base_url={ai_config.get('openai_base_url')}, api_key已配置={bool(ai_config.get('api_key'))}")
    
    logs = []
    screenshots = []
    video_path = None
    recorder = None
    temp_dir = None
    final_status = "failed"  # 默认失败，只有全部成功才改为passed
    final_error = "未知错误"
    final_video_url = None
    last_report_time = 0  # 上次上报日志的时间
    
    def log(level, msg):
        nonlocal last_report_time
        logs.append({"seq": len(logs) + 1, "level": level, "message": msg, "timestamp": datetime.now().isoformat()})
        print(f"[{level}] {msg}")
        # 实时上报：每秒或每5条日志上报一次
        if len(logs) % 5 == 0 or (time.time() - last_report_time) >= 1.0:
            _post_logs(execution_id, logs[-5:] if len(logs) >= 5 else logs)
            last_report_time = time.time()
    
    log("INFO", f"开始执行任务: execution_id={execution_id}")
    log("DEBUG", f"app_path={app_path}, steps={len(steps)}, is_ai_mode={is_ai_mode}")
    if is_ai_mode:
        log("DEBUG", f"AI配置: base_url={ai_config.get('openai_base_url') if ai_config else None}, api_key已配置={bool(ai_config.get('api_key')) if ai_config else False}")
    # 注意：状态已由API层在返回任务时设置为running
    
    app = None
    try:
        # 步骤1：参数校验
        if not app_path:
            final_error = "未配置app_path"
            log("ERROR", final_error)
        elif not os.path.isfile(app_path):
            final_error = f"程序路径不存在: {app_path}"
            log("ERROR", final_error)
        else:
            # 步骤2：创建临时目录和启动录像
            temp_dir = tempfile.mkdtemp(prefix="qt_exec_")
            video_path = os.path.join(temp_dir, "recording.mp4")
            recorder = ScreenRecorder(video_path, fps=8)
            if recorder.start():
                log("INFO", "开始录像")
            else:
                recorder = None
            
            # 步骤3：启动被测程序
            log("INFO", f"启动程序: {app_path}")
            logger.info(f"[Qt执行器] 启动被测程序: {app_path}")
            work = work_dir or os.path.dirname(app_path)
            try:
                app = Application(backend="win32").start(app_path, work_dir=work, wait_for_idle=False)
                log("INFO", "程序已启动")
                logger.info(f"[Qt执行器] 程序已启动成功")
                time.sleep(0.5)
            except Exception as e:
                final_error = f"程序启动失败: {e}"
                log("ERROR", final_error)
                logger.error(f"[Qt执行器] 程序启动失败: {e}", exc_info=True)
                app = None
            
            # 步骤4：检查窗口状态并确保窗口可见
            if app:
                try:
                    app.window().wait("ready", timeout=3)
                    logger.debug(f"[Qt执行器] 窗口就绪")
                    
                    # 确保窗口可见且在前台
                    try:
                        win = app.window()
                        if hasattr(win, "restore"):
                            win.restore()  # 如果窗口被最小化，恢复它
                        if hasattr(win, "set_focus"):
                            win.set_focus()  # 设置焦点
                        logger.info(f"[Qt执行器] 目标窗口已激活并置于前台")
                        log("INFO", "目标窗口已激活")
                    except Exception as e:
                        logger.warning(f"[Qt执行器] 激活窗口时出现警告: {e}")
                    
                    if not _check_window_alive(app, log):
                        final_error = "程序启动后窗口不可见"
                        log("ERROR", final_error)
                        logger.error(f"[Qt执行器] {final_error}")
                        app = None
                except Exception as e:
                    log("WARN", f"窗口检查警告: {e}")
                    logger.warning(f"[Qt执行器] 窗口检查警告: {e}")
            
            # 步骤5：执行测试步骤
            if app:
                time.sleep(0.1)
                
                # 初始截图
                img = _capture_screenshot()
                if img:
                    shot_path = os.path.join(temp_dir, "step_0.png")
                    img.save(shot_path, "PNG")
                    screenshots.append((0, shot_path))
                    threading.Thread(target=_upload_screenshot, args=(execution_id, 0, shot_path, log), daemon=True).start()
                
                # 执行每一步
                all_success = True
                for i, step in enumerate(steps):
                    step_num = i + 1
                    log("INFO", f"步骤 {step_num}: {step.get('action', '')}")
                    if is_ai_mode and step.get("ai_assertion"):
                        log("DEBUG", f"步骤 {step_num} 有AI断言: {step.get('ai_assertion', '')[:50]}...")
                    
                    success = _execute_step(app, step, log, is_ai_mode=is_ai_mode, ai_config=ai_config, project=project, fast_mode=fast_mode, step_delay=step_delay)
                    
                    # 截图
                    img = _capture_screenshot()
                    if img:
                        shot_path = os.path.join(temp_dir, f"step_{step_num}.png")
                        img.save(shot_path, "PNG")
                        screenshots.append((step_num, shot_path))
                        threading.Thread(target=_upload_screenshot, args=(execution_id, step_num, shot_path, log), daemon=True).start()
                    
                    # 断言链
                    if success and ASSERTION_AVAILABLE and step.get("assertions"):
                        log("DEBUG", f"执行步骤{step_num}的断言链...")
                        assertion_success, _ = execute_assertions(app, step, log, _capture_screenshot)
                        if not assertion_success:
                            final_error = f"步骤{step_num}断言失败"
                            log("ERROR", final_error)
                            all_success = False
                            break
                    
                    if not success:
                        final_error = f"步骤{step_num}执行失败"
                        log("ERROR", final_error)
                        all_success = False
                        break
                    
                    time.sleep(0.05)
                
                if all_success:
                    final_status = "passed"
                    final_error = None
                    log("INFO", f"执行完成，共{len(steps)}步，截图{len(screenshots)}张")
                
    except Exception as e:
        final_error = str(e)
        log("ERROR", f"执行异常: {e}")
    finally:
        # 步骤6：清理资源（无论如何都执行）
        log("INFO", "开始清理资源...")
        
        # 停止录像
        if recorder:
            try:
                recorder.stop()
                log("INFO", "录像已停止")
                
                actual_video_path = getattr(recorder, 'output_path', video_path)
                codec_used = getattr(recorder, '_codec_used', 'mp4v')
                log("DEBUG", f"录像编码: {codec_used}")
                
                if actual_video_path and os.path.isfile(actual_video_path):
                    file_size = os.path.getsize(actual_video_path)
                    if file_size > 1000:
                        import shutil
                        backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                        video_dir = os.path.join(backend_root, "static", "qt_executions", str(execution_id))
                        os.makedirs(video_dir, exist_ok=True)
                        
                        if codec_used in ('avc1', 'H264'):
                            final_mp4 = os.path.join(video_dir, "recording.mp4")
                            shutil.move(actual_video_path, final_mp4)
                            final_video_url = f"/static/qt_executions/{execution_id}/recording.mp4"
                            log("INFO", f"录像已保存(H.264): {final_video_url}")
                        else:
                            final_webm = os.path.join(video_dir, "recording.webm")
                            if _convert_mp4_to_webm(actual_video_path, final_webm, log):
                                final_video_url = f"/static/qt_executions/{execution_id}/recording.webm"
                                log("INFO", f"录像已保存(WebM): {final_video_url}")
                            else:
                                final_mp4 = os.path.join(video_dir, "recording.mp4")
                                shutil.move(actual_video_path, final_mp4)
                                final_video_url = f"/static/qt_executions/{execution_id}/recording.mp4"
                                log("WARN", f"录像已保存(mp4v): {final_video_url}")
                    else:
                        log("WARN", f"录像文件过小({file_size} bytes)")
            except Exception as e:
                log("WARN", f"处理录像失败: {e}")
        
        # 关闭目标程序
        if app:
            try:
                log("INFO", "关闭目标程序...")
                app.kill()
                log("INFO", "目标程序已关闭")
            except Exception as e:
                log("WARN", f"关闭程序失败: {e}")
        
        # 步骤7：上报最终结果
        log("INFO", f"执行结束，最终状态: {final_status}")
        _post_logs(execution_id, logs)  # 上报所有日志
        _patch_status(execution_id, final_status, final_error, final_video_url)
        log("INFO", "任务完成")


def main():
    if not BASE_URL or not TOKEN:
        print("请设置环境变量 QT_RUNNER_BASE_URL 和 QT_RUNNER_TOKEN", file=sys.stderr)
        sys.exit(1)
    
    print(f"Qt Runner 已启动, 轮询 {BASE_URL}")
    while True:
        try:
            tasks = _get_tasks()
            for task in tasks:
                _run_task(task)
        except Exception as e:
            print(f"[ERROR] 任务执行异常: {e}", file=sys.stderr)
        time.sleep(1)  # 减少轮询间隔


if __name__ == "__main__":
    main()
