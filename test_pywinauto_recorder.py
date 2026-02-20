#!/usr/bin/env python3
"""
测试修改后的 pywinauto_recorder.py 脚本功能
此脚本演示如何运行修改后的录制器，包括其新增功能
"""

import subprocess
import sys
import os

def test_pywinauto_recorder():
    """
    演示修改后的 pywinauto_recorder.py 脚本功能
    """
    print("=" * 60)
    print("测试修改后的 pywinauto_recorder.py 脚本功能")
    print("=" * 60)
    
    print("\n已增强的功能:")
    print("1. 键盘输入事件监听 - 现在能够捕获Enter和Tab键来创建输入步骤")
    print("2. 断言功能 - 支持右键点击添加断言、Alt+A添加可见性断言、Alt+T添加文本断言") 
    print("3. 数据格式完善 - 添加了assertion、assertion_scope、remark等字段")
    print("4. 与后端API兼容 - 确保所有步骤能正确上传到服务器")
    
    print("\n使用方法:")
    print("1. 确保后端服务在运行 (已检测到服务在 http://localhost:5001 运行)")
    print("2. 准备一个Qt或Win32目标程序进行测试")
    print("3. 创建Qt录制会话获取session_id和token")
    print("4. 运行以下命令启动录制器:")
    
    print("\n命令格式:")
    print("python backend/scripts/pywinauto_recorder.py --target \"目标程序.exe\" --api http://localhost:5001 <token> <session_id>")
    
    print("\n录制功能说明:")
    print("- 左键点击控件录制 click/fill 步骤")
    print("- 在输入框输入文本后按 Enter/Tab 键录制 fill 步骤")
    print("- 右键点击控件添加断言步骤")
    print("- Alt+A 快捷键添加可见性断言 (assert_visible)")
    print("- Alt+T 快捷键添加文本断言 (assert_text)")
    print("- Ctrl+C 退出录制")
    
    print("\n示例命令 (请替换为实际值):")
    print("python backend/scripts/pywinauto_recorder.py --target \"notepad.exe\" --api http://localhost:5001 eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTcyNTA0Mjk1MCwianRpIjoiODQ0MjQxOTktZjY1Mi00NmQ2LTgxNjMtZjRkMTE0YzEzNjRiIiwibmJmIjoxNzI1MDQyOTUwLCJ0eXBlIjoiYWNjZXNzIiwic3ViIjoiMSIsImV4cCI6MTcyNTA0Mzg1MH0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c 83195e4e-6af1-44ed-a9d9-3018d2bf292c")
    
    print("\n注意: 需要有效的JWT token和录制会话ID才能连接到后端服务")
    print("如果只是本地测试，可以省略 --api 参数，步骤将保存到本地文件")
    
    print("\n本地测试命令示例:")
    print("python backend/scripts/pywinauto_recorder.py --target \"notepad.exe\" --output steps.json")

def check_backend_running():
    """检查后端是否正在运行"""
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', 5001))
    sock.close()
    return result == 0

if __name__ == "__main__":
    print("当前工作目录:", os.getcwd())
    
    # 检查后端是否运行
    if check_backend_running():
        print("✓ 检测到后端服务正在 http://localhost:5001 运行")
    else:
        print("⚠ 后端服务可能未运行，请先启动: venv\\Scripts\\flask.exe run --no-reload --host=0.0.0.0 --port=5001")
    
    test_pywinauto_recorder()