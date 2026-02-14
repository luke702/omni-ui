#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Playwright浏览器中文字体配置
用于解决UI执行时浏览器中文乱码问题
"""

import os
from typing import Dict, Any


def get_chinese_font_preferences() -> Dict[str, Any]:
    """
    获取中文字体偏好设置
    """
    return {
        # 字体相关的浏览器首选项
        "webkit.webprefs.fonts.standard": "Microsoft YaHei,SimHei,PingFang SC,Hiragino Sans GB,Noto Sans CJK SC,sans-serif",
        "webkit.webprefs.fonts.fixed": "Consolas,Monaco,Microsoft YaHei Mono,Noto Sans Mono CJK SC,monospace",
        "webkit.webprefs.fonts.serif": "SimSun,宋体,Microsoft YaHei,PingFang SC,Noto Serif CJK SC,serif",
        "webkit.webprefs.fonts.sans-serif": "Microsoft YaHei,SimHei,PingFang SC,Hiragino Sans GB,Noto Sans CJK SC,sans-serif",
        "webkit.webprefs.fonts.cursive": "KaiTi,楷体,STKaiti,华文楷体,cursive",
        "webkit.webprefs.fonts.fantasy": "LiSu,隶书,STLiti,华文隶书,fantasy",
        "webkit.webprefs.default-font-size": 16,
        "webkit.webprefs.default-fixed-font-size": 14,
        "webkit.webprefs.minimum-font-size": 12,
        
        # 编码相关设置
        "intl.accept_languages": "zh-CN,zh,en-US,en",
        "intl.charset.default": "UTF-8",
        
        # 其他UI相关设置
        "browser.display.use_document_fonts": 1,
        "gfx.downloadable_fonts.enabled": True,
        "gfx.font_rendering.directwrite.enabled": True,
    }


def get_browser_context_args() -> Dict[str, Any]:
    """
    获取浏览器上下文参数，专门针对中文显示优化
    """
    return {
        "locale": "zh-CN",
        "timezone_id": "Asia/Shanghai",
        "extra_http_headers": {
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-US;q=0.7",
            "Accept-Charset": "utf-8;q=0.9,*;q=0.8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        },
        "permissions": ["clipboard-read", "clipboard-write"],
        "color_scheme": "light",
        "reduced_motion": "no-preference",
        # 添加字体相关的上下文选项
        "java_script_enabled": True,
        "bypass_csp": False,
    }


def setup_chinese_environment():
    """
    设置中文环境变量
    """
    env_vars = {
        "LANG": "zh_CN.UTF-8",
        "LC_ALL": "zh_CN.UTF-8", 
        "LANGUAGE": "zh_CN:zh",
        "TZ": "Asia/Shanghai"
    }
    
    for key, value in env_vars.items():
        if key not in os.environ:
            os.environ[key] = value
            print(f"设置环境变量: {key}={value}")


# 导出主要函数
__all__ = [
    "get_chinese_font_preferences",
    "get_browser_context_args", 
    "setup_chinese_environment"
]