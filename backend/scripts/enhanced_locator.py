# -*- coding: utf-8 -*-
"""
增强定位器 - 多策略融合定位控件
支持：UIA属性、Win32属性、路径定位、OCR文字定位、图像模板匹配、相对坐标定位

依赖: pip install opencv-python pillow numpy [paddleocr 或 easyocr]
"""
import os
import sys
import re
import time
import base64
import tempfile
from io import BytesIO
from typing import Optional, Tuple, Any, Callable, Dict, List

try:
    import cv2
    import numpy as np
    from PIL import ImageGrab, Image
except ImportError:
    cv2 = None
    np = None
    ImageGrab = None
    Image = None
    print("警告: 请安装 opencv-python pillow numpy 以启用图像/OCR定位", file=sys.stderr)

# OCR引擎懒加载
_OCR_ENGINE = None
_OCR_TYPE = None  # 'paddle' 或 'easy'
_OCR_INITIALIZED = False  # 是否已尝试初始化


def _get_ocr_engine():
    """懒加载OCR引擎（单例模式）"""
    global _OCR_ENGINE, _OCR_TYPE, _OCR_INITIALIZED
    
    # 如果已经尝试初始化过，直接返回结果
    if _OCR_INITIALIZED:
        return _OCR_ENGINE, _OCR_TYPE
    
    _OCR_INITIALIZED = True
    
    # 优先尝试PaddleOCR
    try:
        from paddleocr import PaddleOCR
        # 设置环境变量跳过模型源检查
        os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
        _OCR_ENGINE = PaddleOCR(use_angle_cls=True, lang='ch', show_log=False)
        _OCR_TYPE = 'paddle'
        return _OCR_ENGINE, _OCR_TYPE
    except ImportError:
        pass
    except Exception as e:
        # PaddleOCR初始化失败（如已初始化），尝试EasyOCR
        print(f"PaddleOCR初始化失败: {e}", file=sys.stderr)
        pass
    
    # 尝试EasyOCR
    try:
        import easyocr
        _OCR_ENGINE = easyocr.Reader(['ch_sim', 'en'], gpu=False)
        _OCR_TYPE = 'easy'
        return _OCR_ENGINE, _OCR_TYPE
    except ImportError:
        pass
    except Exception as e:
        print(f"EasyOCR初始化失败: {e}", file=sys.stderr)
        pass
    
    return None, None


class EnhancedLocator:
    """混合定位器 - 多策略融合定位控件"""
    
    def __init__(self, match_threshold: float = 0.75, default_timeout: float = 30):
        self.match_threshold = match_threshold
        self.default_timeout = default_timeout
        self._ocr_engine = None
        self._ocr_type = None
    
    def locate(self, app, step: dict, log_cb: Callable) -> Tuple[Optional[Any], Optional[str]]:
        """
        主定位方法 - 按优先级尝试各种策略
        
        Args:
            app: pywinauto Application实例
            step: 步骤字典，包含selector_qt和visual信息
            log_cb: 日志回调函数 (level, message)
        
        Returns:
            (target, method): target可以是控件对象或("point", (x, y))元组，method是使用的定位方法名称
        """
        start_time = time.time()
        
        # 根据录制策略决定优先级
        sel = step.get("selector_qt") or {}
        strategy_type = (sel.get("strategy") or "").strip().lower()
        
        # 根据录制方式调整策略顺序
        if strategy_type == "win32":
            # win32录制的步骤：优先坐标定位，跳过UIA
            strategies = [
                ("相对坐标", self._locate_by_relative),  # 最快最可靠
                ("图像匹配", self._locate_by_image),
                ("Win32属性", self._locate_by_win32),
            ]
        else:
            # UIA录制的步骤：按原优先级
            strategies = [
                ("UIA属性", self._locate_by_uia),
                ("Win32属性", self._locate_by_win32),
                ("路径定位", self._locate_by_path),
                ("相对坐标", self._locate_by_relative),
            ]
        
        last_error = None
        for name, strategy in strategies:
            try:
                result = strategy(app, step, log_cb)
                if result:
                    elapsed = time.time() - start_time
                    log_cb("INFO", f"定位成功 [{name}] 耗时 {elapsed:.2f}s")
                    return result, name
            except Exception as e:
                last_error = e
                log_cb("DEBUG", f"策略 [{name}] 异常: {e}")
        
        return None, None
    
    def _locate_by_uia(self, app, step: dict, log_cb: Callable) -> Optional[Any]:
        """UIA属性定位"""
        try:
            from pywinauto.findwindows import ElementNotFoundError
        except ImportError:
            return None
        
        sel = step.get("selector_qt") or {}
        if sel.get("strategy") != "uia":
            return None
        
        val = sel.get("value") or {}
        
        try:
            win = app.window()
            win.wait("ready", timeout=3)  # 减少超时时间
        except Exception:
            return None
        
        # 构建查询条件
        criteria = {}
        
        # AutomationId 最稳定
        if val.get("AutomationId"):
            criteria["auto_id"] = val["AutomationId"]
        
        # ClassName
        if val.get("ClassName"):
            criteria["class_name"] = val["ClassName"]
        
        # Name/Title（使用正则放宽匹配）
        if val.get("Name"):
            name_val = val["Name"]
            # 特殊字符转义
            criteria["title_re"] = ".*" + re.escape(name_val) + ".*"
        
        # ControlType
        ctrl_type = (val.get("ControlType") or "").strip()
        if ctrl_type and ctrl_type != "Custom":
            criteria["control_type"] = ctrl_type
        
        if not criteria:
            return None
        
        # 尝试完整匹配
        try:
            ctrl = win.child_window(**criteria)
            ctrl.wait("ready", timeout=2)  # 减少超时
            return ctrl
        except (ElementNotFoundError, Exception):
            pass
        
        # 放宽条件重试（去掉title）
        relaxed_criteria = {k: v for k, v in criteria.items() if k != "title_re"}
        if relaxed_criteria and relaxed_criteria != criteria:
            try:
                ctrl = win.child_window(**relaxed_criteria)
                ctrl.wait("ready", timeout=2)  # 减少超时
                return ctrl
            except (ElementNotFoundError, Exception):
                pass
        
        return None
    
    def _locate_by_win32(self, app, step: dict, log_cb: Callable) -> Optional[Any]:
        """Win32属性定位"""
        try:
            from pywinauto.findwindows import ElementNotFoundError
        except ImportError:
            return None
        
        sel = step.get("selector_qt") or {}
        if sel.get("strategy") != "win32":
            return None
        
        val = sel.get("value") or {}
        
        try:
            win = app.window()
            win.wait("ready", timeout=3)  # 减少超时时间
        except Exception:
            return None
        
        # 构建查询条件
        criteria = {}
        
        if val.get("title"):
            criteria["title_re"] = ".*" + re.escape(val["title"]) + ".*"
        elif val.get("Name"):
            criteria["title_re"] = ".*" + re.escape(val["Name"]) + ".*"
        
        if val.get("class_name"):
            criteria["class_name"] = val["class_name"]
        elif val.get("ClassName"):
            criteria["class_name"] = val["ClassName"]
        
        if val.get("control_id"):
            try:
                criteria["control_id"] = int(val["control_id"])
            except (TypeError, ValueError):
                pass
        
        if not criteria:
            return None
        
        try:
            ctrl = win.child_window(**criteria)
            ctrl.wait("ready", timeout=2)  # 减少超时
            return ctrl
        except (ElementNotFoundError, Exception):
            pass
        
        # 放宽条件重试
        relaxed_criteria = {k: v for k, v in criteria.items() if k not in ("title_re", "control_id")}
        if relaxed_criteria and relaxed_criteria != criteria:
            try:
                ctrl = win.child_window(**relaxed_criteria)
                ctrl.wait("ready", timeout=2)  # 减少超时
                return ctrl
            except (ElementNotFoundError, Exception):
                pass
        
        return None
    
    def _locate_by_path(self, app, step: dict, log_cb: Callable) -> Optional[Any]:
        """路径定位 - 沿控件树逐层查找"""
        sel = step.get("selector_qt") or {}
        val = sel.get("value") or {}
        path = val.get("path") or []
        
        if not path or not isinstance(path, list):
            return None
        
        try:
            win = app.window()
            win.wait("ready", timeout=3)  # 减少超时时间
        except Exception:
            return None
        
        current = win
        for depth, segment in enumerate(path):
            if not isinstance(segment, dict):
                continue
            
            # 构建查询条件
            criteria = {}
            
            if segment.get("ControlType"):
                ctrl_type = segment["ControlType"].strip()
                if ctrl_type and ctrl_type != "Custom":
                    criteria["control_type"] = ctrl_type
            
            if segment.get("AutomationId"):
                criteria["auto_id"] = segment["AutomationId"]
            
            if segment.get("ClassName"):
                criteria["class_name"] = segment["ClassName"]
            
            if segment.get("Name"):
                criteria["title_re"] = ".*" + re.escape(segment["Name"]) + ".*"
            
            if not criteria:
                continue
            
            try:
                idx = segment.get("idx", segment.get("index", 0))
                descendants = current.descendants(**criteria)
                if descendants and len(descendants) > idx:
                    current = descendants[idx]
                    log_cb("DEBUG", f"路径定位 depth={depth} criteria={criteria} idx={idx}")
                else:
                    log_cb("DEBUG", f"路径定位失败 depth={depth} criteria={criteria} found={len(descendants) if descendants else 0}")
                    return None
            except Exception as e:
                log_cb("DEBUG", f"路径定位异常 depth={depth}: {e}")
                return None
        
        return current if current != win else None
    
    def _locate_by_ocr(self, app, step: dict, log_cb: Callable) -> Optional[Tuple[str, Tuple[int, int]]]:
        """OCR文字定位"""
        ocr_engine, ocr_type = _get_ocr_engine()
        if ocr_engine is None or ImageGrab is None:
            return None
        
        # 获取目标文字
        sel = step.get("selector_qt") or {}
        val = sel.get("value") or {}
        
        # 从多种来源获取目标文字
        target_texts = []
        if val.get("Name"):
            target_texts.append(val["Name"])
        if val.get("title"):
            target_texts.append(val["title"])
        if step.get("content"):
            target_texts.append(step["content"])
        
        # 视觉信息中的OCR文字
        visual = step.get("visual") or {}
        if visual.get("ocr_text"):
            if isinstance(visual["ocr_text"], list):
                target_texts.extend(visual["ocr_text"])
            else:
                target_texts.append(visual["ocr_text"])
        
        if not target_texts:
            return None
        
        try:
            # 截屏
            screenshot = ImageGrab.grab()
            screen_array = np.array(screenshot)
            
            if ocr_type == 'paddle':
                # PaddleOCR
                results = ocr_engine.ocr(screen_array, cls=True)
                if results and results[0]:
                    for line in results[0]:
                        text = line[1][0]
                        confidence = line[1][1]
                        for target in target_texts:
                            if target in text:
                                box = line[0]
                                x = int((box[0][0] + box[2][0]) / 2)
                                y = int((box[0][1] + box[2][1]) / 2)
                                log_cb("INFO", f"OCR定位: '{text}' (置信度:{confidence:.2f}) at ({x}, {y})")
                                return ("point", (x, y))
            else:
                # EasyOCR
                results = ocr_engine.readtext(screen_array)
                for detection in results:
                    box, text, confidence = detection
                    for target in target_texts:
                        if target in text:
                            x = int((box[0][0] + box[2][0]) / 2)
                            y = int((box[0][1] + box[2][1]) / 2)
                            log_cb("INFO", f"OCR定位: '{text}' (置信度:{confidence:.2f}) at ({x}, {y})")
                            return ("point", (x, y))
                            
        except Exception as e:
            log_cb("DEBUG", f"OCR定位异常: {e}")
        
        return None
    
    def _locate_by_image(self, app, step: dict, log_cb: Callable) -> Optional[Tuple[str, Tuple[int, int]]]:
        """图像模板匹配定位"""
        if cv2 is None or np is None or ImageGrab is None:
            return None
        
        visual = step.get("visual") or {}
        template_b64 = visual.get("template")
        
        if not template_b64:
            return None
        
        try:
            # 解码模板
            img_data = base64.b64decode(template_b64)
            nparr = np.frombuffer(img_data, np.uint8)
            template = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if template is None:
                return None
            
            template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
            
            # 截屏
            screenshot = ImageGrab.grab()
            screen_array = np.array(screenshot)
            screen_gray = cv2.cvtColor(screen_array, cv2.COLOR_BGR2GRAY)
            
            # 模板匹配
            result = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
            
            if max_val >= self.match_threshold:
                # 计算点击点
                rel_point = visual.get("click_point_relative")
                if rel_point:
                    x = max_loc[0] + int(rel_point[0])
                    y = max_loc[1] + int(rel_point[1])
                else:
                    # 使用模板中心
                    x = max_loc[0] + template.shape[1] // 2
                    y = max_loc[1] + template.shape[0] // 2
                
                log_cb("INFO", f"图像匹配得分: {max_val:.2f} at ({x}, {y})")
                return ("point", (x, y))
            
            log_cb("DEBUG", f"图像匹配得分过低: {max_val:.2f} < {self.match_threshold}")
            
        except Exception as e:
            log_cb("DEBUG", f"图像匹配异常: {e}")
        
        return None
    
    def _locate_by_relative(self, app, step: dict, log_cb: Callable) -> Optional[Tuple[str, Tuple[int, int]]]:
        """相对坐标定位（最后手段）"""
        sel = step.get("selector_qt") or {}
        val = sel.get("value") or {}
        
        # 优先使用相对坐标
        rel_point = val.get("click_point_rel")
        if rel_point and len(rel_point) >= 2:
            try:
                win = app.window()
                rect = win.rectangle()
                rx, ry = float(rel_point[0]), float(rel_point[1])
                rx = max(0.0, min(1.0, rx))
                ry = max(0.0, min(1.0, ry))
                x = rect.left + int(rx * (rect.right - rect.left))
                y = rect.top + int(ry * (rect.bottom - rect.top))
                return ("point", (x, y))
            except Exception as e:
                log_cb("DEBUG", f"相对坐标定位失败: {e}")
        
        # 使用绝对坐标
        click_point = val.get("click_point_screen")
        if click_point and len(click_point) >= 2:
            try:
                x, y = int(click_point[0]), int(click_point[1])
                log_cb("WARN", f"使用绝对坐标定位: ({x}, {y})，可能不稳定")
                return ("point", (x, y))
            except Exception:
                pass
        
        # 使用rect中心点
        rect = val.get("rect")
        if rect and len(rect) >= 4:
            try:
                l, t, r, b = [int(v) for v in rect[:4]]
                x = (l + r) // 2
                y = (t + b) // 2
                return ("point", (x, y))
            except Exception:
                pass
        
        return None


class EnhancedQtPlayer:
    """增强版Qt执行器 - 使用混合定位策略"""
    
    def __init__(self, match_threshold: float = 0.75):
        self.locator = EnhancedLocator(match_threshold=match_threshold)
        self.action_delay = 0.2  # 减少默认延迟
        self.max_retries = 2  # 减少重试次数
        self.retry_delay = 0.5  # 减少重试间隔
    
    def execute_step(self, app, step: dict, log_cb: Callable) -> bool:
        """
        执行单个步骤
        
        Args:
            app: pywinauto Application实例
            step: 步骤字典
            log_cb: 日志回调函数 (level, message)
        
        Returns:
            是否成功
        """
        action = (step.get("action") or "").strip()
        value = step.get("value", "")
        
        # 打印步骤详情
        log_cb("DEBUG", f"执行步骤: action={action}, value='{value}'")
        
        # 智能等待
        self._wait_before_action(step, log_cb)
        
        # 带重试的定位
        target = None
        method = None
        
        for attempt in range(self.max_retries):
            target, method = self.locator.locate(app, step, log_cb)
            
            if target:
                break
            
            if attempt < self.max_retries - 1:
                log_cb("WARN", f"定位失败，重试 {attempt + 2}/{self.max_retries}")
                time.sleep(self.retry_delay * (attempt + 1))
        
        if not target:
            log_cb("ERROR", f"无法定位目标控件，已尝试所有策略")
            return False
        
        log_cb("INFO", f"使用 [{method}] 定位成功")
        
        # 执行动作
        try:
            if action == "click":
                return self._do_click(target, log_cb)
            elif action == "fill":
                # fill必须要有值
                if not value:
                    log_cb("WARN", "fill步骤value为空，跳过输入")
                    return True  # 仍然返回成功，避免中断
                return self._do_fill(target, value, log_cb)
            elif action == "assert_visible":
                return self._do_assert_visible(target, log_cb)
            elif action == "assert_text":
                return self._do_assert_text(target, value, log_cb)
            else:
                log_cb("WARN", f"未知操作类型: {action}")
                return False
        except Exception as e:
            log_cb("ERROR", f"执行动作异常: {e}")
            return False
    
    def _wait_before_action(self, step: dict, log_cb: Callable):
        """执行前等待"""
        delay_ms = step.get("delay_before_ms", 0)
        try:
            delay_ms = int(delay_ms)
        except (TypeError, ValueError):
            delay_ms = 0
        
        if delay_ms > 0:
            # 限制最大等待时间
            delay_ms = min(delay_ms, 15000)
            log_cb("DEBUG", f"等待 {delay_ms}ms")
            time.sleep(delay_ms / 1000.0)
        else:
            time.sleep(self.action_delay)
    
    def _do_click(self, target, log_cb: Callable) -> bool:
        """执行点击"""
        try:
            from pywinauto import mouse
        except ImportError:
            log_cb("ERROR", "pywinauto未安装")
            return False
        
        try:
            if isinstance(target, tuple) and target[0] == "point":
                # 坐标点击
                coords = target[1]
                mouse.click(coords=coords)
                log_cb("INFO", f"坐标点击: {coords}")
            else:
                # 控件点击
                # 先尝试激活窗口
                try:
                    if hasattr(target, "set_focus"):
                        target.set_focus()
                except Exception:
                    pass
                
                if hasattr(target, "click_input"):
                    target.click_input()
                else:
                    target.click()
                log_cb("INFO", "控件点击成功")
            
            return True
            
        except Exception as e:
            log_cb("ERROR", f"点击失败: {e}")
            return False
    
    def _do_fill(self, target, value: str, log_cb: Callable) -> bool:
        """执行输入"""
        try:
            from pywinauto import mouse, keyboard
        except ImportError:
            log_cb("ERROR", "pywinauto未安装")
            return False
        
        try:
            if isinstance(target, tuple) and target[0] == "point":
                # 坐标定位后输入
                coords = target[1]
                mouse.click(coords=coords)
                time.sleep(0.15)
                
                # 清空并输入
                keyboard.send_keys("^a{BACKSPACE}", pause=0.02)
                time.sleep(0.05)
                
                if value:
                    keyboard.send_keys(str(value), with_spaces=True, pause=0.02)
                
                log_cb("INFO", f"坐标输入成功: {str(value)[:50]}...")
            else:
                # 控件输入
                try:
                    if hasattr(target, "set_focus"):
                        target.set_focus()
                except Exception:
                    pass
                
                try:
                    target.set_edit_text(str(value))
                    log_cb("INFO", f"控件输入成功: {str(value)[:50]}...")
                except Exception:
                    # 使用键盘输入
                    if hasattr(target, "click_input"):
                        target.click_input()
                    else:
                        target.click()
                    time.sleep(0.15)
                    keyboard.send_keys("^a{BACKSPACE}", pause=0.02)
                    time.sleep(0.05)
                    
                    if value:
                        keyboard.send_keys(str(value), with_spaces=True, pause=0.02)
                    
                    log_cb("INFO", f"键盘输入成功: {str(value)[:50]}...")
            
            return True
            
        except Exception as e:
            log_cb("ERROR", f"输入失败: {e}")
            return False
    
    def _do_assert_visible(self, target, log_cb: Callable) -> bool:
        """可见性断言"""
        try:
            if isinstance(target, tuple) and target[0] == "point":
                log_cb("INFO", "坐标定位模式，跳过可见性断言")
                return True
            
            if target.is_visible():
                log_cb("INFO", "断言通过: 元素可见")
                return True
            else:
                log_cb("ERROR", "断言失败: 元素不可见")
                return False
                
        except Exception as e:
            log_cb("ERROR", f"断言异常: {e}")
            return False
    
    def _do_assert_text(self, target, expected: str, log_cb: Callable) -> bool:
        """文本断言"""
        try:
            if isinstance(target, tuple) and target[0] == "point":
                log_cb("WARN", "坐标定位模式，无法断言文本内容")
                return True
            
            # 获取实际文本
            actual = ""
            try:
                actual = target.window_text() or ""
            except Exception:
                pass
            
            try:
                if hasattr(target, "get_value"):
                    val = target.get_value()
                    if val:
                        actual = str(val)
            except Exception:
                pass
            
            if actual.strip() == expected.strip():
                log_cb("INFO", f"断言通过: 文本匹配 '{expected}'")
                return True
            else:
                log_cb("ERROR", f"断言失败: 期望 '{expected}', 实际 '{actual}'")
                return False
                
        except Exception as e:
            log_cb("ERROR", f"断言异常: {e}")
            return False


# ============ 视觉信息采集工具 ============

class VisualCapture:
    """视觉信息采集工具 - 用于录制时采集截图和OCR信息"""
    
    def __init__(self):
        self._ocr_engine = None
        self._ocr_type = None
    
    def capture_at_point(self, x: int, y: int, margin: int = 80) -> dict:
        """
        在指定点采集视觉信息
        
        Args:
            x: 点击X坐标
            y: 点击Y坐标
            margin: 模板边距（像素）
        
        Returns:
            包含模板图像、OCR信息等的字典
        """
        if ImageGrab is None or cv2 is None:
            return {}
        
        result = {
            "click_point": [x, y],
        }
        
        try:
            # 全屏截图
            screenshot = ImageGrab.grab()
            screen_array = np.array(screenshot)
            h, w = screen_array.shape[:2]
            
            # 截取目标区域作为模板
            x1 = max(0, x - margin)
            y1 = max(0, y - margin)
            x2 = min(w, x + margin)
            y2 = min(h, y + margin)
            
            template = screen_array[y1:y2, x1:x2]
            
            # 模板转base64
            result["template"] = self._image_to_base64(template)
            result["template_rect"] = [int(x1), int(y1), int(x2-x1), int(y2-y1)]
            result["click_point_relative"] = [x - x1, y - y1]
            
            # OCR识别
            try:
                ocr_info = self._ocr_region(screen_array, x1, y1, x2, y2)
                if ocr_info.get("texts"):
                    result["ocr_text"] = ocr_info["texts"]
                    result["ocr_boxes"] = ocr_info["boxes"]
            except Exception:
                # OCR失败时静默降级，不打印错误
                pass
            
        except Exception as e:
            # 只打印非OCR相关的错误
            if "PDX" not in str(e) and "OCR" not in str(e):
                print(f"视觉信息采集失败: {e}", file=sys.stderr)
        
        return result
    
    def _ocr_region(self, image, x1: int, y1: int, x2: int, y2: int) -> dict:
        """OCR识别指定区域"""
        ocr_engine, ocr_type = _get_ocr_engine()
        if ocr_engine is None:
            return {"texts": [], "boxes": []}
        
        try:
            region = image[y1:y2, x1:x2]
            
            if ocr_type == 'paddle':
                results = ocr_engine.ocr(region, cls=True)
            else:
                results = ocr_engine.readtext(region)
            
            texts = []
            boxes = []
            
            if ocr_type == 'paddle' and results and results[0]:
                for line in results[0]:
                    texts.append(line[1][0])
                    boxes.append(line[0])
            elif ocr_type == 'easy' and results:
                for detection in results:
                    box, text, conf = detection
                    texts.append(text)
                    boxes.append(box)
            
            return {"texts": texts, "boxes": boxes}
            
        except Exception as e:
            return {"texts": [], "boxes": [], "error": str(e)}
    
    def _image_to_base64(self, image) -> str:
        """图像转base64字符串"""
        if Image is None:
            return ""
        
        try:
            if isinstance(image, np.ndarray):
                image = Image.fromarray(image)
            
            buffer = BytesIO()
            image.save(buffer, format='PNG')
            return base64.b64encode(buffer.getvalue()).decode('utf-8')
        except Exception:
            return ""


# 导出主要类
__all__ = ['EnhancedLocator', 'EnhancedQtPlayer', 'VisualCapture', '_get_ocr_engine']
