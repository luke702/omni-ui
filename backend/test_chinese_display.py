#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Playwright浏览器中文显示功能
"""

import os
import sys
from playwright.sync_api import sync_playwright

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from playwright_font_config import get_browser_context_args, setup_chinese_environment


def test_chinese_display():
    """测试中文显示功能"""
    print("开始测试Playwright浏览器中文显示...")
    
    # 设置中文环境
    setup_chinese_environment()
    
    with sync_playwright() as p:
        # 启动浏览器
        browser = p.chromium.launch(headless=False)  # 使用非无头模式便于观察
        print(f"浏览器已启动: {browser}")
        
        try:
            # 获取浏览器上下文参数
            context_args = get_browser_context_args()
            print(f"浏览器上下文参数: {context_args}")
            
            # 创建浏览器上下文
            context = browser.new_context(**context_args)
            page = context.new_page()
            
            # 测试页面 - 包含各种中文内容
            test_html = """
            <!DOCTYPE html>
            <html lang="zh-CN">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>中文显示测试</title>
                <style>
                    body { 
                        font-family: "Microsoft YaHei", "SimHei", "PingFang SC", "Hiragino Sans GB", sans-serif;
                        padding: 20px;
                        line-height: 1.6;
                    }
                    .test-section {
                        margin: 20px 0;
                        padding: 15px;
                        border: 1px solid #ddd;
                        border-radius: 5px;
                    }
                    h1, h2 { color: #333; }
                    .chinese-text { font-size: 16px; }
                    .special-chars { font-size: 18px; color: #d32f2f; }
                </style>
            </head>
            <body>
                <h1>Playwright中文显示测试</h1>
                
                <div class="test-section">
                    <h2>基础中文文本测试</h2>
                    <p class="chinese-text">这是测试中文显示的基本文本内容。包括简体中文、繁体中文等不同字符集。</p>
                    <p class="chinese-text">人工智能自动化测试平台正在运行中...</p>
                </div>
                
                <div class="test-section">
                    <h2>特殊字符测试</h2>
                    <p class="special-chars">特殊符号：！@#￥%……&*（）——+{}|：“《》？</p>
                    <p class="special-chars">标点符号：，。、；：？！""''（）【】《》</p>
                </div>
                
                <div class="test-section">
                    <h2>混合内容测试</h2>
                    <p>中英文混合：Hello 世界！Welcome to AI 测试平台。Test 123 测试 456。</p>
                    <p>数字混合：2024年是中国龙年，Version 2.0 发布了。</p>
                </div>
                
                <div class="test-section">
                    <h2>UI元素测试</h2>
                    <button style="padding: 10px 20px; margin: 5px; font-size: 16px;">点击按钮</button>
                    <input type="text" placeholder="请输入中文内容..." style="padding: 8px; font-size: 16px; width: 200px;">
                    <select style="padding: 8px; font-size: 16px;">
                        <option>请选择选项</option>
                        <option>测试选项一</option>
                        <option>Test Option 2</option>
                    </select>
                </div>
                
                <div class="test-section">
                    <h2>状态信息</h2>
                    <p>当前时间： <span id="current-time"></span></p>
                    <p>浏览器语言： <span id="browser-language"></span></p>
                    <p>字体族： <span id="font-family"></span></p>
                </div>
                
                <script>
                    // 更新状态信息
                    document.getElementById('current-time').textContent = new Date().toLocaleString('zh-CN');
                    document.getElementById('browser-language').textContent = navigator.language || navigator.userLanguage;
                    document.getElementById('font-family').textContent = getComputedStyle(document.body).fontFamily;
                    
                    // 按钮点击事件
                    document.querySelector('button').addEventListener('click', function() {
                        alert('按钮点击成功！Hello World! 你好世界！');
                    });
                </script>
            </body>
            </html>
            """
            
            # 导航到测试页面
            page.set_content(test_html)
            print("测试页面已加载")
            
            # 等待用户观察
            input("请观察浏览器中的中文显示效果，按回车键继续...")
            
            # 截图保存
            screenshot_path = "chinese_test_screenshot.png"
            page.screenshot(path=screenshot_path, full_page=True)
            print(f"截图已保存到: {screenshot_path}")
            
            # 测试页面标题和基本内容
            title = page.title()
            print(f"页面标题: {title}")
            
            # 测试获取中文文本
            chinese_text = page.locator('.chinese-text').first.text_content()
            print(f"获取到的中文文本: {chinese_text}")
            
            # 关闭页面
            context.close()
            print("测试完成！")
            
        except Exception as e:
            print(f"测试过程中出现错误: {e}")
            import traceback
            traceback.print_exc()
        finally:
            browser.close()


if __name__ == "__main__":
    test_chinese_display()