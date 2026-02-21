# -*- coding: utf-8 -*-
"""
Qt 步骤录制器（仅 Win32 API，不加载 UIA / uiautomationcore.dll，避免崩溃）。
录制结果与 qt_spy 步骤格式兼容，strategy=win32，可由 qt_runner 用 pywinauto win32 后端回放。
增强版：支持视觉信息采集（截图、OCR），提升回放定位稳定性。

用法:
  python pywinauto_recorder.py --target "MyApp.exe" [--output steps.json]
  python pywinauto_recorder.py --target "MyApp.exe" --api http://127.0.0.1:5001 <token> <session_id>

依赖: pip install pywin32 pynput [requests] [opencv-python pillow numpy paddleocr]
  pywin32: WindowFromPoint / 窗口属性
  pynput: 全局鼠标监听
  requests: 仅在使用 --api 时需要
  opencv-python pillow numpy: 视觉信息采集（可选）
  paddleocr: OCR识别（可选）
"""
import argparse
import json
import os
import queue
import sys
import threading
import time

try:
    import win32gui
    import win32process
    import win32api
except ImportError:
    print("请安装: pip install pywin32", file=sys.stderr)
    sys.exit(1)

try:
    from pynput import mouse
    from pynput.keyboard import Key, Controller as KeyController
except ImportError:
    print("请安装: pip install pynput", file=sys.stderr)
    sys.exit(1)

# 导入视觉信息采集工具（可选）
try:
    from enhanced_locator import VisualCapture
    VISUAL_CAPTURE_AVAILABLE = True
    _visual_capture = VisualCapture()
except ImportError:
    VISUAL_CAPTURE_AVAILABLE = False
    _visual_capture = None


def _get_exe_path_from_pid(pid):
    try:
        import win32con
        h = win32api.OpenProcess(
            win32con.PROCESS_QUERY_INFORMATION | win32con.PROCESS_VM_READ,
            False,
            pid,
        )
        if not h:
            return ""
        path = win32process.GetModuleFileNameEx(h, None)
        try:
            win32api.CloseHandle(h)
        except Exception:
            pass
        return (path or "").strip()
    except Exception:
        return ""


def _is_target_process(exe_path, target_exe):
    if not target_exe or not target_exe.strip():
        return True
    if not exe_path:
        return False
    target = target_exe.strip().lower()
    base = os.path.basename(exe_path).lower()
    return base == target or base == target.replace(".exe", "") + ".exe"


def _center_of_hwnd(hwnd):
    """返回窗口客户区或外接矩形的中心点 (x, y) 屏幕坐标。"""
    try:
        r = win32gui.GetWindowRect(hwnd)
        if r and len(r) == 4:
            return (int((r[0] + r[2]) / 2), int((r[1] + r[3]) / 2))
    except Exception:
        pass
    return (0, 0)


def _get_window_info(hwnd):
    """仅用 Win32 API 获取窗口标题、类名、control_id，不调用 UIA。"""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return None
    try:
        title = (win32gui.GetWindowText(hwnd) or "").strip()
        class_name = (win32gui.GetClassName(hwnd) or "").strip()
        ctrl_id = win32gui.GetDlgCtrlID(hwnd)
        if ctrl_id == 0 or ctrl_id == -1:
            ctrl_id = None
    except Exception:
        return None
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    return {
        "title": title,
        "class_name": class_name,
        "control_id": ctrl_id if ctrl_id else None,
        "pid": pid,
    }


def _build_step_win32(action, value, content_value=None, content=None, assertion=None, assertion_scope='element', remark=None, visual=None):
    """构建与 qt_spy 兼容的步骤结构，strategy=win32。"""
    step = {
        "action": action,
        "selector_qt": {
            "strategy": "win32",
            "value": value,
        },
        "timestamp": int(time.time() * 1000),
    }
    if content_value is not None:
        step["content_value"] = content_value
    if content is not None:
        step["content"] = content
    if assertion is not None:
        step["assertion"] = assertion
    if assertion_scope is not None:
        step["assertion_scope"] = assertion_scope
    if remark is not None:
        step["remark"] = remark
    if visual is not None:
        step["visual"] = visual
    return step


def _is_edit_like(class_name):
    """判断控件是否是输入框类型"""
    c = (class_name or "").lower()
    
    # 标准Windows输入框类名
    if c in (
        "edit", "richedit", "richedit20w", "richedit20a",
        "textbox", "input", "searchbox",
    ):
        return True
    
    # Qt输入框类名（可能带版本号前缀如 Qt5152QLineEdit）
    if "qlineedit" in c or "qtextedit" in c or "qplaintextedit" in c:
        return True
    
    # 通用输入框关键词
    if any(kw in c for kw in [
        "lineedit", "textedit", "plaintext", 
        "input", "edit", "textbox", "searchbox",
        "memo", "richtext",
    ]):
        return True
    
    # Qt特定：包含QWidget且以数字结尾的可能是自定义输入控件
    # 这是一种启发式判断，可能需要根据实际情况调整
    # if "qwidget" in c:
    #     return True
    
    return False


def _get_window_text_win32(hwnd):
    """单窗口：先 GetWindowText，空则 WM_GETTEXT。"""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return ""
    try:
        s = (win32gui.GetWindowText(hwnd) or "").strip()
        if s:
            return s
    except Exception:
        pass
    try:
        import ctypes
        WM_GETTEXT = 0x000D
        WM_GETTEXTLENGTH = 0x000E
        length = win32api.SendMessage(hwnd, WM_GETTEXTLENGTH, 0, 0)
        if length <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.SendMessageW(hwnd, WM_GETTEXT, length + 1, ctypes.byref(buf))
        return (buf.value or "").strip()
    except Exception:
        return ""


def _enum_child_windows(hwnd):
    """枚举 hwnd 的所有子窗口（递归）。"""
    result = []
    try:
        def callback(child, _):
            result.append(child)
            return True
        win32gui.EnumChildWindows(hwnd, callback, None)
    except Exception:
        pass
    return result


def _get_edit_text(hwnd):
    """从输入框及其子窗口、父窗口尝试读取文本（兼容 Qt 等：文本可能在子/父控件）。"""
    if not hwnd or not win32gui.IsWindow(hwnd):
        return ""
    candidates = [hwnd]
    try:
        parent = win32gui.GetParent(hwnd)
        if parent:
            candidates.append(parent)
    except Exception:
        pass
    for c in candidates:
        s = _get_window_text_win32(c)
        if s:
            return s
    for child in _enum_child_windows(hwnd):
        s = _get_window_text_win32(child)
        if s:
            return s
    return ""


def _get_edit_text_via_clipboard(hwnd):
    """通过 Ctrl+A Ctrl+C 复制到剪贴板再读取（兜底，仅当 Win32 读不到时用）。会短暂占用剪贴板。"""
    try:
        import win32clipboard
        # 先尝试设置前台窗口
        try:
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            pass
        time.sleep(0.15)  # 增加等待时间
        
        # 保存旧剪贴板内容
        old = None
        try:
            win32clipboard.OpenClipboard()
            try:
                old = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            except Exception:
                old = None
            win32clipboard.CloseClipboard()
        except Exception:
            old = None
        
        # 清空剪贴板
        try:
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.CloseClipboard()
        except Exception:
            pass
        
        k = KeyController()
        # 全选
        k.press(Key.ctrl)
        k.press("a")
        k.release("a")
        k.release(Key.ctrl)
        time.sleep(0.1)  # 增加等待时间
        # 复制
        k.press(Key.ctrl)
        k.press("c")
        k.release("c")
        k.release(Key.ctrl)
        time.sleep(0.15)  # 增加等待时间
        
        # 读取剪贴板
        text = ""
        try:
            win32clipboard.OpenClipboard()
            try:
                s = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                text = (s or "").strip()
                print(f"[DEBUG] 剪贴板获取文本: '{text}'", file=sys.stderr)
            except Exception as e:
                print(f"[DEBUG] 剪贴板读取失败: {e}", file=sys.stderr)
                text = ""
            win32clipboard.CloseClipboard()
            
            # 恢复旧剪贴板内容
            if old is not None:
                try:
                    win32clipboard.OpenClipboard()
                    win32clipboard.EmptyClipboard()
                    win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, old)
                except Exception:
                    pass
                try:
                    win32clipboard.CloseClipboard()
                except Exception:
                    pass
            return text
        except Exception as e:
            print(f"[DEBUG] 剪贴板操作异常: {e}", file=sys.stderr)
            return ""
    except Exception as e:
        print(f"[DEBUG] _get_edit_text_via_clipboard 异常: {e}", file=sys.stderr)
        return ""


def _get_edit_text_via_pywinauto(hwnd):
    """使用 pywinauto 的 win32 后端获取输入框文本（兜底方案）。"""
    try:
        from pywinauto import Application
        from pywinauto.controls.hwndwrapper import HwndWrapper
        
        # 使用 win32 后端连接到窗口
        wrapper = HwndWrapper(hwnd)
        
        # 尝试获取文本
        text = ""
        
        # 方法1: window_text()
        try:
            text = (wrapper.window_text() or "").strip()
            if text:
                print(f"[DEBUG] pywinauto window_text: '{text}'", file=sys.stderr)
                return text
        except Exception:
            pass
        
        # 方法2: texts() 获取所有文本
        try:
            texts = wrapper.texts()
            if texts:
                for t in texts:
                    if t and t.strip():
                        text = t.strip()
                        print(f"[DEBUG] pywinauto texts: '{text}'", file=sys.stderr)
                        return text
        except Exception:
            pass
        
        return ""
    except Exception as e:
        print(f"[DEBUG] _get_edit_text_via_pywinauto 异常: {e}", file=sys.stderr)
        return ""


def run_recorder(target_exe, output_path=None, api_base=None, api_token=None, session_id=None):
    """运行录制：仅 Win32，不加载 UIA。点击输入框后再点击其它控件时，会补录输入框内容。"""
    steps = []
    current_pid = os.getpid()
    last_edit_hwnd = [None]
    last_edit_selector_value = [None]
    last_edit_content = [None]
    last_edit_cached_value = [""]
    stop_poll = [False]

    def poll_edit_value():
        while not stop_poll[0]:
            time.sleep(0.4)
            if stop_poll[0]:
                break
            h = last_edit_hwnd[0]
            if h and win32gui.IsWindow(h):
                try:
                    t = _get_edit_text(h)
                    if t is not None:
                        last_edit_cached_value[0] = t
                except Exception:
                    pass
            else:
                last_edit_cached_value[0] = ""

    poll_thread = threading.Thread(target=poll_edit_value, daemon=True)
    poll_thread.start()

    upload_queue = queue.Queue()
    upload_stop = [False]

    def _upload_worker():
        """后台线程：从队列取步骤上传，避免阻塞鼠标回调。"""
        import requests
        while not upload_stop[0]:
            try:
                step = upload_queue.get(timeout=0.5)
                if upload_stop[0]:
                    break
                r = requests.put(
                    f"{api_base.rstrip('/')}/api/v1/qt/recording/sessions/{session_id}/steps",
                    headers={"Authorization": f"Bearer {api_token}", "Content-Type": "application/json"},
                    json={"steps": [step]},
                    timeout=10,
                )
                if r.status_code not in (200, 201):
                    print(f"上报步骤失败: {r.status_code} {r.text[:200]}", file=sys.stderr)
            except queue.Empty:
                continue
            except Exception as e:
                print(f"上报步骤失败: {e}", file=sys.stderr)
        upload_queue.task_done()

    if api_base and api_token and session_id:
        try:
            import requests  # 先检查依赖，再启动上传线程
            upload_thread = threading.Thread(target=_upload_worker, daemon=True)
            upload_thread.start()
        except ImportError:
            print("使用 --api 需安装: pip install requests", file=sys.stderr)
            upload_thread = None
    else:
        upload_thread = None

    def emit_step(step, click_x=None, click_y=None):
        """发送步骤，可选地采集视觉信息，并计算 delay_before_ms"""
        # 计算 delay_before_ms（与上一步的时间间隔）
        current_ts = step.get("timestamp", 0)
        if last_step_timestamp[0] > 0 and current_ts > 0:
            delay_ms = current_ts - last_step_timestamp[0]
            # 只记录有意义的延迟（大于100ms），过滤掉快速连续点击
            if delay_ms > 100:
                step["delay_before_ms"] = delay_ms
        last_step_timestamp[0] = current_ts
        
        # 采集视觉信息（如果有点击坐标且视觉采集可用）
        if click_x is not None and click_y is not None and VISUAL_CAPTURE_AVAILABLE and _visual_capture:
            try:
                visual_info = _visual_capture.capture_at_point(click_x, click_y)
                if visual_info:
                    # 只保留关键信息，避免数据过大
                    step["visual"] = {
                        "click_point": visual_info.get("click_point"),
                        "click_point_relative": visual_info.get("click_point_relative"),
                        "template": visual_info.get("template"),
                        "ocr_text": visual_info.get("ocr_text", [])[:5],  # 只保留前5个文字
                    }
            except Exception:
                # 视觉信息采集失败时静默降级，不影响主流程
                pass
        
        steps.append(step)
        if output_path:
            try:
                with open(output_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(step, ensure_ascii=False) + "\n")
            except Exception as e:
                print(f"写入文件失败: {e}", file=sys.stderr)
        if upload_thread is not None:
            try:
                upload_queue.put_nowait(step)
            except Exception:
                pass
        print(json.dumps(step, ensure_ascii=False))

    typing_buffer = [""]
    recording_keys = [False]
    target_pid_for_keys = [None]
    # 用于跟踪键盘修饰符状态
    alt_pressed = [False]
    # 推断的输入框信息（当无法通过句柄识别时）
    inferred_edit_selector = [None]  # 最后一次点击的选择器（用于推断输入框）
    inferred_edit_content = [None]
    inferred_edit_hwnd = [None]
    last_click_time = [0]  # 最后一次点击的时间戳
    last_step_timestamp = [0]  # 上一步的时间戳，用于计算 delay_before_ms

    def on_key(key):
        # 检查是否在目标进程中
        try:
            fg = win32gui.GetForegroundWindow()
            _, fg_pid = win32process.GetWindowThreadProcessId(fg)
        except Exception:
            return
        
        # 如果没有正在录制键盘，但检测到键盘输入，尝试推断输入框
        if not recording_keys[0]:
            # 检查是否在目标进程且最近有点击操作
            if fg_pid == target_pid_for_keys[0] and inferred_edit_selector[0] is not None:
                # 最近5秒内有点击操作，推断用户可能在输入
                if time.time() - last_click_time[0] < 5.0:
                    # 开始记录键盘输入
                    recording_keys[0] = True
                    typing_buffer[0] = ""
                    # 使用推断的输入框信息
                    last_edit_hwnd[0] = inferred_edit_hwnd[0]
                    last_edit_selector_value[0] = inferred_edit_selector[0]
                    last_edit_content[0] = inferred_edit_content[0]
                    # 清除推断信息，防止重复触发
                    inferred_edit_selector[0] = None
                    inferred_edit_content[0] = None
                    inferred_edit_hwnd[0] = None
                    print(f"[INFO] 推断输入框，开始记录键盘输入", file=sys.stderr)
            else:
                return
        
        if fg_pid != target_pid_for_keys[0]:
            return
        try:
            if key == Key.backspace:
                typing_buffer[0] = typing_buffer[0][:-1]
                return
            if key == Key.enter:
                # Enter键表示输入完成，提交当前输入内容
                text_input = typing_buffer[0].strip()
                click_point = last_edit_selector_value[0].get("click_point_screen") if last_edit_selector_value[0] else None
                if text_input and last_edit_hwnd[0] and last_edit_selector_value[0]:
                    selector_value = dict(last_edit_selector_value[0])
                    # 创建输入步骤
                    fill_step = _build_step_win32("fill", selector_value, content=last_edit_content[0])
                    fill_step["value"] = text_input
                    if click_point and len(click_point) >= 2:
                        emit_step(fill_step, click_point[0], click_point[1])
                    else:
                        emit_step(fill_step)
                elif last_edit_hwnd[0] and last_edit_selector_value[0]:
                    # 如果当前输入框没有内容，尝试获取实际的文本值
                    selector_value = dict(last_edit_selector_value[0])
                    # 短暂延迟以确保UI更新
                    time.sleep(0.1)
                    actual_text = (_get_edit_text(last_edit_hwnd[0]) or "").strip()
                    if not actual_text and last_edit_hwnd[0] and win32gui.IsWindow(last_edit_hwnd[0]):
                        actual_text = (_get_edit_text_via_clipboard(last_edit_hwnd[0]) or "").strip()
                    if actual_text:
                        fill_step = _build_step_win32("fill", selector_value, content=last_edit_content[0])
                        fill_step["value"] = actual_text
                        if click_point and len(click_point) >= 2:
                            emit_step(fill_step, click_point[0], click_point[1])
                        else:
                            emit_step(fill_step)
                # 重置状态，避免点击其他控件时重复上报
                typing_buffer[0] = ""
                last_edit_hwnd[0] = None
                last_edit_selector_value[0] = None
                last_edit_content[0] = None
                last_edit_cached_value[0] = ""
                recording_keys[0] = False
                return
            if key == Key.tab:
                # Tab键也可以表示输入完成
                text_input = typing_buffer[0].strip()
                click_point = last_edit_selector_value[0].get("click_point_screen") if last_edit_selector_value[0] else None
                if text_input and last_edit_hwnd[0] and last_edit_selector_value[0]:
                    selector_value = dict(last_edit_selector_value[0])
                    fill_step = _build_step_win32("fill", selector_value, content=last_edit_content[0])
                    fill_step["value"] = text_input
                    if click_point and len(click_point) >= 2:
                        emit_step(fill_step, click_point[0], click_point[1])
                    else:
                        emit_step(fill_step)
                elif last_edit_hwnd[0] and last_edit_selector_value[0]:
                    # 如果当前输入框没有内容，尝试获取实际的文本值
                    selector_value = dict(last_edit_selector_value[0])
                    # 短暂延迟以确保UI更新
                    time.sleep(0.1)
                    actual_text = (_get_edit_text(last_edit_hwnd[0]) or "").strip()
                    if not actual_text and last_edit_hwnd[0] and win32gui.IsWindow(last_edit_hwnd[0]):
                        actual_text = (_get_edit_text_via_clipboard(last_edit_hwnd[0]) or "").strip()
                    if actual_text:
                        fill_step = _build_step_win32("fill", selector_value, content=last_edit_content[0])
                        fill_step["value"] = actual_text
                        if click_point and len(click_point) >= 2:
                            emit_step(fill_step, click_point[0], click_point[1])
                        else:
                            emit_step(fill_step)
                # 重置状态，避免点击其他控件时重复上报
                typing_buffer[0] = ""
                last_edit_hwnd[0] = None
                last_edit_selector_value[0] = None
                last_edit_content[0] = None
                last_edit_cached_value[0] = ""
                recording_keys[0] = False
                return
            # 添加快捷键支持断言功能
            if hasattr(key, 'char') and key.char == 'a' and alt_pressed[0]:
                # Alt+A: 添加可见性断言
                if last_edit_hwnd[0] and last_edit_selector_value[0]:
                    selector_value = dict(last_edit_selector_value[0])
                    assertion_step = _build_step_win32("assert_visible", selector_value, content=last_edit_content[0], 
                                                    assertion="visible", assertion_scope="element")
                    click_point = selector_value.get("click_point_screen") if selector_value else None
                    if click_point and len(click_point) >= 2:
                        emit_step(assertion_step, click_point[0], click_point[1])
                    else:
                        emit_step(assertion_step)
                    print(f"添加了可见性断言: {last_edit_content[0]}")
                    alt_pressed[0] = False  # 重置状态
                    return
            if hasattr(key, 'char') and key.char == 't' and alt_pressed[0]:
                # Alt+T: 添加文本断言
                if last_edit_hwnd[0] and last_edit_selector_value[0]:
                    selector_value = dict(last_edit_selector_value[0])
                    assertion_step = _build_step_win32("assert_text", selector_value, content=last_edit_content[0],
                                                    assertion="text", assertion_scope="element", 
                                                    remark="请修改此值为期望的文本内容")
                    assertion_step["value"] = "expected_text_here"  # 需要用户后续修改
                    click_point = selector_value.get("click_point_screen") if selector_value else None
                    if click_point and len(click_point) >= 2:
                        emit_step(assertion_step, click_point[0], click_point[1])
                    else:
                        emit_step(assertion_step)
                    print(f"添加了文本断言: {last_edit_content[0]}")
                    alt_pressed[0] = False  # 重置状态
                    return
            if hasattr(key, "char") and key.char:
                typing_buffer[0] += key.char
                print(f"[DEBUG] 键盘捕获: '{key.char}', buffer='{typing_buffer[0]}'", file=sys.stderr)
        except Exception as e:
            print(f"[DEBUG] 键盘监听异常: {e}", file=sys.stderr)

    def on_click(x, y, button, pressed):
        if not pressed or button != mouse.Button.left:
            return
        ix, iy = int(x), int(y)
        try:
            hwnd = win32gui.WindowFromPoint((ix, iy))
        except Exception:
            return
        if not hwnd:
            return
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if pid == current_pid:
                return
        except Exception:
            return
        exe_path = _get_exe_path_from_pid(pid)
        if not _is_target_process(exe_path, target_exe):
            return
        info = _get_window_info(hwnd)
        if not info:
            return

        # Qt 等框架常把输入框画在主窗口内，WindowFromPoint 得到的是主窗口；用 GetFocus 识别实际获得焦点的编辑控件
        if not _is_edit_like(info.get("class_name") or ""):
            try:
                time.sleep(0.06)
                focus = win32gui.GetFocus()
                if focus and win32gui.IsWindow(focus):
                    try:
                        _, focus_pid = win32process.GetWindowThreadProcessId(focus)
                        if focus_pid == pid:
                            if focus == hwnd or win32gui.IsChild(hwnd, focus):
                                info_focus = _get_window_info(focus)
                                if info_focus and _is_edit_like(info_focus.get("class_name") or ""):
                                    hwnd = focus
                                    info = info_focus
                            else:
                                try:
                                    root_hwnd = win32gui.GetAncestor(hwnd, 2)
                                    root_focus = win32gui.GetAncestor(focus, 2)
                                    if root_hwnd and root_focus and root_hwnd == root_focus:
                                        info_focus = _get_window_info(focus)
                                        if info_focus and _is_edit_like(info_focus.get("class_name") or ""):
                                            hwnd = focus
                                            info = info_focus
                                            ix, iy = _center_of_hwnd(focus)
                                except Exception:
                                    pass
                    except Exception:
                        pass
            except Exception:
                pass

        selector_value = {
            "title": info["title"],
            "class_name": info["class_name"],
            "click_point_screen": [ix, iy],
        }
        try:
            r = win32gui.GetWindowRect(hwnd)
            if r and len(r) == 4:
                selector_value["rect"] = [int(r[0]), int(r[1]), int(r[2]), int(r[3])]
        except Exception:
            pass
        try:
            GA_ROOT = 2
            root = win32gui.GetAncestor(hwnd, GA_ROOT)
            if root and win32gui.IsWindow(root):
                r = win32gui.GetWindowRect(root)
                left, top, right, bottom = r
                w, h = right - left, bottom - top
                if w > 0 and h > 0:
                    rx = max(0.0, min(1.0, (ix - left) / w))
                    ry = max(0.0, min(1.0, (iy - top) / h))
                    selector_value["click_point_rel"] = [round(rx, 4), round(ry, 4)]
        except Exception:
            pass
        if info.get("control_id") is not None:
            selector_value["control_id"] = info["control_id"]
        if info.get("pid") is not None:
            selector_value["pid"] = info["pid"]
        action = "fill" if _is_edit_like(info.get("class_name") or "") else "click"
        content = (info.get("title") or info.get("class_name") or "").strip() or None

        if last_edit_hwnd[0] is not None and last_edit_selector_value[0] is not None:
            # 检查是否点击了不同的位置（通过坐标判断，而非hwnd）
            # Qt应用的所有控件都共享主窗口句柄，所以需要用坐标来区分
            last_click_point = last_edit_selector_value[0].get("click_point_screen")
            current_click_point = selector_value.get("click_point_screen")
            
            # 如果点击位置不同（距离超过30像素），认为是不同的输入框
            is_different_element = True
            if last_click_point and current_click_point:
                dx = abs(last_click_point[0] - current_click_point[0])
                dy = abs(last_click_point[1] - current_click_point[1])
                if dx < 30 and dy < 30:
                    is_different_element = False
            
            if is_different_element:
                print(f"[DEBUG] 检测到之前的输入框，准备上报fill步骤, hwnd={last_edit_hwnd[0]}", file=sys.stderr)
                recording_keys[0] = False
                # 给一点时间让输入生效
                time.sleep(0.1)
            
            if is_different_element:
                print(f"[DEBUG] 开始获取输入框文本, hwnd={last_edit_hwnd[0]}", file=sys.stderr)
                
                # 1) 优先键盘缓冲区
                edit_text = (typing_buffer[0] or "").strip()
                print(f"[DEBUG] 键盘缓冲区: '{edit_text}'", file=sys.stderr)
                
                # 2) Qt 等控件 WM_GETTEXT 常无效，尽早用剪贴板兜底
                if not edit_text and last_edit_hwnd[0] and win32gui.IsWindow(last_edit_hwnd[0]):
                    time.sleep(0.1)
                    edit_text = (typing_buffer[0] or "").strip()
                    print(f"[DEBUG] 再次检查键盘缓冲区: '{edit_text}'", file=sys.stderr)
                
                if not edit_text and last_edit_hwnd[0] and win32gui.IsWindow(last_edit_hwnd[0]):
                    print(f"[DEBUG] 尝试剪贴板方式获取文本...", file=sys.stderr)
                    edit_text = (_get_edit_text_via_clipboard(last_edit_hwnd[0]) or "").strip()
                    print(f"[DEBUG] 剪贴板方式结果: '{edit_text}'", file=sys.stderr)
                
                if not edit_text and last_edit_hwnd[0] and win32gui.IsWindow(last_edit_hwnd[0]):
                    print(f"[DEBUG] 尝试 WM_GETTEXT 方式...", file=sys.stderr)
                    edit_text = (_get_edit_text(last_edit_hwnd[0]) or "").strip() or (last_edit_cached_value[0] or "").strip()
                    print(f"[DEBUG] WM_GETTEXT 结果: '{edit_text}'", file=sys.stderr)
                
                # 3) 尝试 pywinauto 方式
                if not edit_text and last_edit_hwnd[0] and win32gui.IsWindow(last_edit_hwnd[0]):
                    print(f"[DEBUG] 尝试 pywinauto 方式...", file=sys.stderr)
                    edit_text = (_get_edit_text_via_pywinauto(last_edit_hwnd[0]) or "").strip()
                    print(f"[DEBUG] pywinauto 结果: '{edit_text}'", file=sys.stderr)
                
                if not edit_text and last_edit_hwnd[0] and win32gui.IsWindow(last_edit_hwnd[0]):
                    try:
                        fg = win32gui.GetFocus()
                        if fg and (fg == last_edit_hwnd[0] or win32gui.IsChild(last_edit_hwnd[0], fg)):
                            edit_text = (_get_edit_text(fg) or _get_window_text_win32(fg) or "").strip()
                            print(f"[DEBUG] 焦点窗口文本: '{edit_text}'", file=sys.stderr)
                    except Exception:
                        pass
                
                if not edit_text:
                    edit_text = (typing_buffer[0] or "").strip()
                
                print(f"[DEBUG] 最终文本: '{edit_text}'", file=sys.stderr)

                # 只要有过“当前是输入框”就上报 fill 步骤（value 可为空，后端会与后续请求合并）
                fill_step = _build_step_win32("fill", dict(last_edit_selector_value[0]), content=last_edit_content[0])
                fill_step["value"] = edit_text if isinstance(edit_text, str) else (str(edit_text) if edit_text is not None else "")
                # 从之前的选择器值中获取坐标
                prev_click_point = last_edit_selector_value[0].get("click_point_screen") if last_edit_selector_value[0] else None
                if prev_click_point and len(prev_click_point) >= 2:
                    emit_step(fill_step, prev_click_point[0], prev_click_point[1])
                else:
                    emit_step(fill_step)
                
                last_edit_hwnd[0] = None
                last_edit_selector_value[0] = None
                last_edit_content[0] = None
                last_edit_cached_value[0] = ""
                typing_buffer[0] = ""

        if action == "fill":
            # 检查是否是同一个输入框
            # 关键：必须比较坐标，因为Qt应用中所有控件共享hwnd和相同的title/class_name
            is_same_edit = False
            if last_edit_selector_value[0]:
                last_pt = last_edit_selector_value[0].get('click_point_screen')
                curr_pt = selector_value.get('click_point_screen')
                if last_pt and curr_pt and len(last_pt) >= 2 and len(curr_pt) >= 2:
                    dx = abs(last_pt[0] - curr_pt[0])
                    dy = abs(last_pt[1] - curr_pt[1])
                    if dx < 30 and dy < 30:
                        is_same_edit = True
            
            if is_same_edit:
                # 同一个输入框，继续记录，不创建新的fill步骤
                return
            
            # 现在开始记录新的输入框
            target_pid_for_keys[0] = pid
            recording_keys[0] = True
            typing_buffer[0] = ""
            last_edit_hwnd[0] = hwnd
            last_edit_selector_value[0] = dict(selector_value)
            last_edit_content[0] = content
            # 清除推断信息（已确认是输入框）
            inferred_edit_selector[0] = None
            inferred_edit_content[0] = None
            inferred_edit_hwnd[0] = None
            # 创建初始的fill步骤，但不设置值（等待用户输入）
            step = _build_step_win32("fill", selector_value, content=content)
            step["value"] = ""
            emit_step(step, ix, iy)
        else:
            # 即使不是输入框，也保存推断信息（用户可能随后开始键盘输入）
            # 这对于 Qt 等无法通过句柄识别输入框的框架很重要
            inferred_edit_selector[0] = dict(selector_value)
            inferred_edit_content[0] = content
            inferred_edit_hwnd[0] = hwnd
            last_click_time[0] = time.time()
            # 关键：设置目标PID，以便键盘监听器能检测到输入
            target_pid_for_keys[0] = pid
            
            step = _build_step_win32("click", selector_value, content=content)
            emit_step(step, ix, iy)

    # 添加右键菜单功能，用于快速添加断言
    def on_click_ext(x, y, button, pressed):
        if not pressed:
            return
        
        # 左键：普通点击/输入录制
        if button == mouse.Button.left:
            on_click(x, y, button, pressed)
        # 右键：添加断言
        elif button == mouse.Button.right:
            ix, iy = int(x), int(y)
            try:
                hwnd = win32gui.WindowFromPoint((ix, iy))
            except Exception:
                return
            if not hwnd:
                return
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                if pid == current_pid:
                    return
            except Exception:
                return
            exe_path = _get_exe_path_from_pid(pid)
            if not _is_target_process(exe_path, target_exe):
                return
            info = _get_window_info(hwnd)
            if not info:
                return
            
            # 创建断言步骤
            selector_value = {
                "title": info["title"],
                "class_name": info["class_name"],
            }
            try:
                r = win32gui.GetWindowRect(hwnd)
                if r and len(r) == 4:
                    selector_value["rect"] = [int(r[0]), int(r[1]), int(r[2]), int(r[3])]
            except Exception:
                pass
            if info.get("control_id") is not None:
                selector_value["control_id"] = info["control_id"]
            if info.get("pid") is not None:
                selector_value["pid"] = info["pid"]
            
            # 默认添加可见性断言
            assertion_step = _build_step_win32("assert_visible", selector_value, content=info.get("title") or info.get("class_name"))
            assertion_step["assertion"] = "visible"
            assertion_step["assertion_scope"] = "element"
            emit_step(assertion_step, ix, iy)
            print(f"断言步骤已添加: {info.get('title') or info.get('class_name')}")

    mouse_listener = mouse.Listener(on_click=on_click_ext)
    key_listener = None
    modifier_listener = None
    try:
        from pynput.keyboard import Listener as KeyListener
        from pynput import keyboard as kb
        
        # 主键盘监听器（处理输入）
        key_listener = KeyListener(on_press=on_key)
        
        # 修饰键监听器（处理组合键）
        def on_modifier_press(key):
            try:
                if key == kb.Key.alt or key == kb.Key.alt_l or key == kb.Key.alt_r:
                    alt_pressed[0] = True
            except AttributeError:
                pass
        
        def on_modifier_release(key):
            try:
                if key == kb.Key.alt or key == kb.Key.alt_l or key == kb.Key.alt_r:
                    alt_pressed[0] = False
            except AttributeError:
                pass
        
        modifier_listener = kb.Listener(on_press=on_modifier_press, on_release=on_modifier_release)
        modifier_listener.start()
        
    except Exception as e:
        print(f"键盘监听未启动，输入框内容可能无法录到: {e}", file=sys.stderr)
    target_desc = target_exe or "(任意)"
    print(f"录制已启动（Win32，不加载 UIA）。目标进程: {target_desc}", file=sys.stderr)
    if output_path:
        print(f"步骤追加写入: {output_path}", file=sys.stderr)
    if api_base:
        print(f"步骤同步到: {api_base} session={session_id}", file=sys.stderr)
    print("左键点击控件录制；点击输入框后直接输入文字，再点击其它处或按Enter/Tab即可录下输入内容。", file=sys.stderr)
    print("右键点击控件可添加断言步骤。Alt+A添加可见性断言，Alt+T添加文本断言。Ctrl+C 退出。", file=sys.stderr)
    mouse_listener.start()
    if key_listener:
        key_listener.start()
    try:
        mouse_listener.join()
    except KeyboardInterrupt:
        pass
    stop_poll[0] = True
    upload_stop[0] = True
    if key_listener:
        try:
            key_listener.stop()
        except Exception:
            pass
    if modifier_listener:
        try:
            modifier_listener.stop()
        except Exception:
            pass
    return steps


def main():
    ap = argparse.ArgumentParser(description="Qt 步骤录制（Win32，不依赖 UIA）")
    ap.add_argument("--target", "-t", default="", help="目标进程 exe 文件名，如 MyApp.exe")
    ap.add_argument("--output", "-o", default="", help="步骤追加写入的 JSON 行文件")
    ap.add_argument("--api", action="store_true", help="启用 API 上报")
    ap.add_argument("base_url", nargs="?", default="", help="--api 时: 后端地址")
    ap.add_argument("token", nargs="?", default="", help="--api 时: Bearer Token")
    ap.add_argument("session_id", nargs="?", default="", help="--api 时: 录制会话 ID")
    args = ap.parse_args()

    api_base = (args.base_url or "").strip()
    api_token = (args.token or "").strip()
    session_id = (args.session_id or "").strip()

    if args.api and (not api_base or not api_token or not session_id):
        print("使用 --api 时必须提供: base_url token session_id", file=sys.stderr)
        sys.exit(1)

    run_recorder(
        target_exe=args.target or "",
        output_path=args.output or None,
        api_base=api_base if args.api else None,
        api_token=api_token if args.api else None,
        session_id=session_id if args.api else None,
    )


if __name__ == "__main__":
    main()
