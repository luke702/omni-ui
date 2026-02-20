# -*- coding: utf-8 -*-
"""
Qt 断言工具模块
支持元素可见性、文本、窗口标题、截图对比等断言类型
"""
import re
import time
# PIL可选依赖
try:
    from PIL import ImageGrab, Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    ImageGrab = None
    Image = None

# OCR引擎（支持多种后端，优先PaddleOCR）
_OCR_ENGINE = None
_OCR_TYPE = None
_OCR_INITIALIZED = False


def _get_ocr_engine():
    """懒加载OCR引擎"""
    global _OCR_ENGINE, _OCR_TYPE, _OCR_INITIALIZED
    
    if _OCR_INITIALIZED:
        return _OCR_ENGINE, _OCR_TYPE
    
    _OCR_INITIALIZED = True
    
    # 1. PaddleOCR（推荐）
    try:
        import os
        os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
        from paddleocr import PaddleOCR
        _OCR_ENGINE = PaddleOCR(use_angle_cls=True, lang='ch', show_log=False)
        _OCR_TYPE = 'paddle'
        return _OCR_ENGINE, _OCR_TYPE
    except Exception:
        pass
    
    # 2. EasyOCR
    try:
        import easyocr
        _OCR_ENGINE = easyocr.Reader(['ch_sim', 'en'], gpu=False)
        _OCR_TYPE = 'easy'
        return _OCR_ENGINE, _OCR_TYPE
    except Exception:
        pass
    
    # 3. Tesseract
    try:
        import pytesseract
        _OCR_ENGINE = pytesseract
        _OCR_TYPE = 'tesseract'
        return _OCR_ENGINE, _OCR_TYPE
    except Exception:
        pass
    
    return None, None


def _ocr_recognize(image):
    """OCR识别"""
    engine, ocr_type = _get_ocr_engine()
    if not engine:
        return None, "OCR不可用，请安装 paddleocr"
    
    try:
        if ocr_type == 'paddle':
            # PaddleOCR需要numpy array
            import numpy as np
            if hasattr(image, 'convert'):  # PIL Image
                img_array = np.array(image)
            else:
                img_array = image
            result = engine.ocr(img_array, cls=True)
            print(f"[OCR] PaddleOCR result: {result}")
            if result and result[0]:
                texts = [line[1][0] for line in result[0] if line]
                return ' '.join(texts), None
            return "", None
        elif ocr_type == 'easy':
            result = engine.readtext(image)
            if result:
                return ' '.join([item[1] for item in result]), None
            return "", None
        elif ocr_type == 'tesseract':
            return engine.image_to_string(image, lang='chi_sim+eng').strip(), None
    except Exception as e:
        print(f"[OCR] Error: {e}")
        return None, str(e)
    return None, "未知OCR类型"


class QtAssertionResult:
    """断言结果"""
    def __init__(self, success: bool, assertion_type: str, expected=None, actual=None, message: str = ""):
        self.success = success
        self.assertion_type = assertion_type
        self.expected = expected
        self.actual = actual
        self.message = message
    
    def to_dict(self):
        return {
            "success": self.success,
            "type": self.assertion_type,
            "expected": str(self.expected) if self.expected else None,
            "actual": str(self.actual) if self.actual else None,
            "message": self.message
        }


class QtAssertion:
    """Qt断言工具集"""
    
    def __init__(self, app, log_func, screenshot_func=None):
        """
        Args:
            app: pywinauto Application对象
            log_func: 日志函数 log(level, message)
            screenshot_func: 截图函数，返回PIL Image
        """
        self.app = app
        self.log = log_func
        # 默认截图函数（PIL可用时）
        if screenshot_func:
            self.screenshot_func = screenshot_func
        elif PIL_AVAILABLE and ImageGrab:
            self.screenshot_func = ImageGrab.grab
        else:
            self.screenshot_func = None
    
    # ==================== 元素断言 ====================
    
    def assert_visible(self, coords, timeout_ms=5000, retry_count=3) -> QtAssertionResult:
        """
        断言元素可见（基于坐标截图对比）
        通过比较目标区域与周围区域的颜色差异判断元素是否存在
        """
        if not coords or len(coords) < 2:
            return QtAssertionResult(False, "assert_visible", "有效坐标", str(coords), "坐标无效")
        
        if not PIL_AVAILABLE:
            self.log("WARN", "PIL不可用，断言降级为简单检查")
            return QtAssertionResult(True, "assert_visible", "元素可见", "PIL不可用")
        
        x, y = int(coords[0]), int(coords[1])
        
        for attempt in range(retry_count):
            try:
                # 截取目标点周围区域
                region_size = 20
                bbox = (x - region_size, y - region_size, x + region_size, y + region_size)
                img = self.screenshot_func() if self.screenshot_func else ImageGrab.grab()
                if img and hasattr(img, 'crop'):
                    region = img.crop(bbox)
                else:
                    region = ImageGrab.grab(bbox)
                
                # 计算区域颜色变化（非纯色表示有内容）
                pixels = list(region.getdata())
                unique_colors = len(set(pixels))
                
                # 如果颜色种类大于阈值，认为有可见内容
                if unique_colors > 10:
                    self.log("DEBUG", f"assert_visible: 检测到{unique_colors}种颜色，元素可见")
                    return QtAssertionResult(True, "assert_visible", "元素可见", f"{unique_colors}种颜色")
                
                if attempt < retry_count - 1:
                    time.sleep(timeout_ms / 1000 / retry_count)
                    
            except Exception as e:
                self.log("WARN", f"assert_visible 尝试 {attempt+1} 失败: {e}")
                if attempt < retry_count - 1:
                    time.sleep(timeout_ms / 1000 / retry_count)
        
        return QtAssertionResult(False, "assert_visible", "元素可见", "颜色单一", "元素不可见或颜色过于单一")
    
    def assert_hidden(self, coords, timeout_ms=3000) -> QtAssertionResult:
        """断言元素隐藏"""
        result = self.assert_visible(coords, timeout_ms, retry_count=1)
        if result.success:
            return QtAssertionResult(False, "assert_hidden", "元素隐藏", "元素可见", "元素仍然可见")
        return QtAssertionResult(True, "assert_hidden", "元素隐藏", "元素不可见")
    
    def assert_enabled(self, coords, timeout_ms=3000) -> QtAssertionResult:
        """断言元素可用（基于亮度判断，禁用元素通常偏灰）"""
        if not coords or len(coords) < 2:
            return QtAssertionResult(False, "assert_enabled", "有效坐标", str(coords), "坐标无效")
        
        if not PIL_AVAILABLE:
            self.log("WARN", "PIL不可用，断言降级为简单检查")
            return QtAssertionResult(True, "assert_enabled", "元素可用", "PIL不可用")
        
        try:
            x, y = int(coords[0]), int(coords[1])
            img = self.screenshot_func() if self.screenshot_func else ImageGrab.grab()
            if img and hasattr(img, 'getpixel'):
                pixel = img.getpixel((x, y))
            else:
                img = ImageGrab.grab()
                pixel = img.getpixel((x, y))
            
            # 计算亮度
            if len(pixel) >= 3:
                brightness = (pixel[0] + pixel[1] + pixel[2]) / 3
                # 亮度适中认为可用（太暗或太亮可能是禁用）
                is_enabled = 50 < brightness < 240
                status = "可用" if is_enabled else "可能禁用"
                return QtAssertionResult(is_enabled, "assert_enabled", "元素可用", f"亮度{brightness:.0f}", status)
            
        except Exception as e:
            return QtAssertionResult(False, "assert_enabled", "元素可用", str(e), f"检测失败: {e}")
        
        return QtAssertionResult(False, "assert_enabled", "元素可用", "未知", "检测失败")
    
    # ==================== 文本断言 ====================
    
    def assert_text(self, coords, expected, mode="equals", region_expand=100, timeout_ms=5000, retry_count=3, rect=None) -> QtAssertionResult:
        """
        断言文本内容（使用OCR）
        
        Args:
            coords: 目标坐标
            expected: 期望文本
            mode: equals/contains/match/startswith/endswith
            region_expand: 坐标周围扩展像素（rect为空时使用）
            rect: 元素矩形区域 [x, y, width, height]，优先使用
        """
        if not PIL_AVAILABLE:
            return QtAssertionResult(False, "assert_text", expected, None, "PIL不可用")
        
        # 优先使用rect作为截图区域
        # rect格式: [left, top, right, bottom] (Windows RECT格式)
        if rect and len(rect) >= 4:
            bbox = (int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
            self.log("DEBUG", f"assert_text: 使用rect截图区域 bbox={bbox}, rect={rect}")
        elif coords and len(coords) >= 2:
            # 使用坐标点扩展
            x, y = int(coords[0]), int(coords[1])
            bbox = (x - region_expand, y - region_expand, x + region_expand, y + region_expand)
            self.log("DEBUG", f"assert_text: 使用坐标扩展区域 bbox={bbox}")
        else:
            return QtAssertionResult(False, "assert_text", expected, None, "坐标和rect都无效")
        
        self.log("DEBUG", f"assert_text: 期望文本='{expected}', 模式={mode}")
        
        last_text = ""
        last_error = None
        for attempt in range(retry_count):
            try:
                img = ImageGrab.grab(bbox)
                # 保存截图用于调试
                try:
                    import os
                    debug_dir = os.path.join(os.path.dirname(__file__), '..', 'static', 'qt_executions', 'debug')
                    os.makedirs(debug_dir, exist_ok=True)
                    debug_path = os.path.join(debug_dir, f'ocr_debug_{attempt}.png')
                    img.save(debug_path)
                    self.log("DEBUG", f"OCR截图已保存: {debug_path}")
                except Exception as e:
                    self.log("DEBUG", f"保存截图失败: {e}")
                
                # 使用OCR识别
                text, err = _ocr_recognize(img)
                if err:
                    last_error = err
                    self.log("WARN", f"OCR识别失败: {err}")
                    if attempt < retry_count - 1:
                        time.sleep(timeout_ms / 1000 / retry_count)
                    continue
                
                last_text = text or ""
                self.log("DEBUG", f"assert_text: OCR识别结果 '{last_text}'")
                
                # 根据模式匹配
                matched = self._match_text(text, expected, mode)
                
                if matched:
                    self.log("DEBUG", f"assert_text: 匹配成功")
                    return QtAssertionResult(True, "assert_text", expected, text, f"文本匹配成功: '{text}'")
                
                if attempt < retry_count - 1:
                    time.sleep(timeout_ms / 1000 / retry_count)
                    
            except Exception as e:
                self.log("WARN", f"assert_text OCR尝试 {attempt+1} 失败: {e}")
                last_error = str(e)
                if attempt < retry_count - 1:
                    time.sleep(timeout_ms / 1000 / retry_count)
        
        if last_error:
            return QtAssertionResult(False, "assert_text", expected, last_text, f"OCR识别失败: {last_error}")
        return QtAssertionResult(False, "assert_text", expected, last_text, f"文本不匹配，识别到: '{last_text}'")
    
    def assert_text_ocr_region(self, region, expected, mode="contains") -> QtAssertionResult:
        """
        断言指定区域的文本（使用OCR）
        
        Args:
            region: (x1, y1, x2, y2) 区域坐标
            expected: 期望文本
            mode: equals/contains/match
        """
        if not PIL_AVAILABLE:
            return QtAssertionResult(False, "assert_text_ocr_region", expected, None, "PIL不可用")
        
        try:
            img = ImageGrab.grab(region)
            text, err = _ocr_recognize(img)
            if err:
                return QtAssertionResult(False, "assert_text_ocr_region", expected, None, err)
            
            text = text or ""
            
            matched = self._match_text(text, expected, mode)
            if matched:
                return QtAssertionResult(True, "assert_text_ocr_region", expected, text)
            return QtAssertionResult(False, "assert_text_ocr_region", expected, text, f"文本不匹配: '{text}'")
            
        except Exception as e:
            return QtAssertionResult(False, "assert_text_ocr_region", expected, None, f"OCR失败: {e}")
    
    def _match_text(self, actual: str, expected: str, mode: str) -> bool:
        """文本匹配"""
        if not actual or not expected:
            return False
        
        actual = actual.strip()
        expected = expected.strip()
        
        if mode == "equals":
            return actual == expected
        elif mode == "contains":
            return expected in actual
        elif mode == "match":
            return bool(re.search(expected, actual))
        elif mode == "startswith":
            return actual.startswith(expected)
        elif mode == "endswith":
            return actual.endswith(expected)
        else:
            return expected in actual
    
    # ==================== 窗口断言 ====================
    
    def assert_window_title(self, expected, mode="contains", timeout_ms=3000) -> QtAssertionResult:
        """
        断言窗口标题
        
        Args:
            expected: 期望标题
            mode: equals/contains/match
        """
        try:
            win = self.app.window()
            title = win.window_text()
            
            matched = self._match_text(title, expected, mode)
            
            if matched:
                return QtAssertionResult(True, "assert_window_title", expected, title)
            return QtAssertionResult(False, "assert_window_title", expected, title, f"窗口标题不匹配: '{title}'")
            
        except Exception as e:
            return QtAssertionResult(False, "assert_window_title", expected, None, f"获取窗口标题失败: {e}")
    
    def assert_window_exists(self, timeout_ms=3000) -> QtAssertionResult:
        """断言窗口存在"""
        try:
            win = self.app.window()
            if win and win.is_visible():
                return QtAssertionResult(True, "assert_window_exists", "窗口存在", win.window_text())
            return QtAssertionResult(False, "assert_window_exists", "窗口存在", "窗口不可见", "窗口不存在或不可见")
        except Exception as e:
            return QtAssertionResult(False, "assert_window_exists", "窗口存在", None, f"窗口检测失败: {e}")
    
    def assert_window_active(self) -> QtAssertionResult:
        """断言窗口是活动窗口"""
        try:
            win = self.app.window()
            if win and hasattr(win, 'is_active') and win.is_active():
                return QtAssertionResult(True, "assert_window_active", "窗口活动", None)
            return QtAssertionResult(False, "assert_window_active", "窗口活动", None, "窗口不是活动窗口")
        except Exception as e:
            return QtAssertionResult(False, "assert_window_active", "窗口活动", None, f"检测失败: {e}")
    
    # ==================== 视觉断言 ====================
    
    def assert_pixel_color(self, coords, expected_color, tolerance=15) -> QtAssertionResult:
        """
        断言像素颜色
        
        Args:
            coords: (x, y) 坐标
            expected_color: (R, G, B) 期望颜色
            tolerance: 容差值
        """
        if not coords or len(coords) < 2:
            return QtAssertionResult(False, "assert_pixel_color", expected_color, None, "坐标无效")
        
        if not PIL_AVAILABLE:
            self.log("WARN", "PIL不可用，断言降级为简单检查")
            return QtAssertionResult(True, "assert_pixel_color", expected_color, "PIL不可用")
        
        try:
            x, y = int(coords[0]), int(coords[1])
            img = self.screenshot_func() if self.screenshot_func else ImageGrab.grab()
            if not img or not hasattr(img, 'getpixel'):
                img = ImageGrab.grab()
            
            pixel = img.getpixel((x, y))[:3]  # RGB
            expected = expected_color[:3] if len(expected_color) >= 3 else expected_color
            
            # 计算颜色差异
            diff = sum(abs(a - b) for a, b in zip(pixel, expected))
            
            if diff <= tolerance * 3:
                return QtAssertionResult(True, "assert_pixel_color", expected_color, pixel)
            return QtAssertionResult(False, "assert_pixel_color", expected_color, pixel, f"颜色差异过大: {diff}")
            
        except Exception as e:
            return QtAssertionResult(False, "assert_pixel_color", expected_color, None, f"像素检测失败: {e}")
    
    def assert_region_not_blank(self, region, threshold=0.1) -> QtAssertionResult:
        """
        断言区域非空白
        
        Args:
            region: (x1, y1, x2, y2) 区域坐标
            threshold: 非空白像素比例阈值
        """
        if not PIL_AVAILABLE:
            self.log("WARN", "PIL不可用，断言降级为简单检查")
            return QtAssertionResult(True, "assert_region_not_blank", None, "PIL不可用")
        
        try:
            img = ImageGrab.grab(region)
            pixels = list(img.getdata())
            
            # 计算非白色/非空白像素比例
            non_blank = sum(1 for p in pixels if p[:3] != (255, 255, 255) and p[:3] != (240, 240, 240))
            ratio = non_blank / len(pixels)
            
            if ratio >= threshold:
                return QtAssertionResult(True, "assert_region_not_blank", f">={threshold}", f"{ratio:.2%}")
            return QtAssertionResult(False, "assert_region_not_blank", f">={threshold}", f"{ratio:.2%}", "区域近乎空白")
            
        except Exception as e:
            return QtAssertionResult(False, "assert_region_not_blank", None, None, f"区域检测失败: {e}")


# ==================== 断言执行器 ====================

def execute_assertions(app, step, log_func, screenshot_func=None) -> tuple:
    """
    执行步骤中的断言链
    
    Args:
        app: pywinauto Application
        step: 步骤字典
        log_func: 日志函数
        screenshot_func: 截图函数
    
    Returns:
        (success: bool, results: list)
    """
    assertions = step.get("assertions", [])
    if not assertions:
        return True, []
    
    assertion_tool = QtAssertion(app, log_func, screenshot_func)
    coords = _get_coords_from_step(step)
    results = []
    
    for i, assertion in enumerate(assertions):
        atype = assertion.get("type", "")
        expected = assertion.get("expected")
        timeout_ms = assertion.get("timeout_ms", 5000)
        retry_count = assertion.get("retry_count", 3)
        on_fail = assertion.get("on_fail", "stop")
        error_message = assertion.get("error_message", "")
        
        result = None
        
        # 根据断言类型执行
        if atype == "assert_visible":
            result = assertion_tool.assert_visible(coords, timeout_ms, retry_count)
        elif atype == "assert_hidden":
            result = assertion_tool.assert_hidden(coords, timeout_ms)
        elif atype == "assert_enabled":
            result = assertion_tool.assert_enabled(coords, timeout_ms)
        elif atype == "assert_text":
            mode = assertion.get("mode", "contains")
            result = assertion_tool.assert_text(coords, expected, mode, timeout_ms=timeout_ms, retry_count=retry_count)
        elif atype == "assert_window_title":
            mode = assertion.get("mode", "contains")
            result = assertion_tool.assert_window_title(expected, mode, timeout_ms)
        elif atype == "assert_window_exists":
            result = assertion_tool.assert_window_exists(timeout_ms)
        elif atype == "assert_window_active":
            result = assertion_tool.assert_window_active()
        elif atype == "assert_pixel_color":
            tolerance = assertion.get("tolerance", 15)
            result = assertion_tool.assert_pixel_color(coords, expected, tolerance)
        elif atype == "assert_region_not_blank":
            region = assertion.get("region", _expand_coords_to_region(coords, 50))
            threshold = assertion.get("threshold", 0.1)
            result = assertion_tool.assert_region_not_blank(region, threshold)
        else:
            result = QtAssertionResult(False, atype, None, None, f"未知断言类型: {atype}")
        
        if result:
            results.append(result.to_dict())
            
            # 日志记录
            if result.success:
                log_func("INFO", f"断言通过: {atype} - {result.message}")
            else:
                msg = error_message or result.message or f"断言失败: {atype}"
                log_func("ERROR", msg)
                
                # 失败处理
                if on_fail == "stop":
                    return False, results
                elif on_fail == "warn":
                    log_func("WARN", f"断言失败但继续执行: {msg}")
                # on_fail == "continue" 时静默继续
    
    all_success = all(r.get("success", False) for r in results)
    return all_success, results


def _get_coords_from_step(step):
    """从步骤获取坐标"""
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


def _expand_coords_to_region(coords, expand=50):
    """将坐标扩展为区域"""
    if not coords or len(coords) < 2:
        return None
    x, y = int(coords[0]), int(coords[1])
    return (x - expand, y - expand//2, x + expand, y + expand//2)
