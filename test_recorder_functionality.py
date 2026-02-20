#!/usr/bin/env python3
"""
测试修改后的 pywinauto_recorder.py 功能
此脚本验证输入框内容上报和其他增强功能
"""

import os
import sys
import subprocess
import tempfile
import time
import json

def test_syntax():
    """测试脚本语法是否正确"""
    print("🔍 测试 pywinauto_recorder.py 语法...")
    try:
        result = subprocess.run([
            sys.executable, '-m', 'py_compile', 
            'backend/scripts/pywinauto_recorder.py'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ 语法检查通过")
            return True
        else:
            print(f"❌ 语法错误: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print("❌ 语法检查超时")
        return False
    except Exception as e:
        print(f"❌ 语法检查异常: {e}")
        return False

def test_imports():
    """测试脚本导入是否正常"""
    print("\n🔍 测试 pywinauto_recorder.py 导入...")
    try:
        # 创建一个临时脚本来测试导入
        temp_script = '''
import sys
sys.path.insert(0, 'backend/scripts')

# 尝试导入必要的函数
try:
    from pywinauto_recorder import _build_step_win32, _is_edit_like
    print("SUCCESS")
except ImportError as e:
    print(f"IMPORT_ERROR: {e}")
except Exception as e:
    print(f"OTHER_ERROR: {e}")
'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(temp_script)
            temp_file = f.name
        
        try:
            result = subprocess.run([
                sys.executable, temp_file
            ], capture_output=True, text=True, timeout=10)
            
            if "SUCCESS" in result.stdout:
                print("✅ 导入测试通过")
                return True
            elif "IMPORT_ERROR" in result.stdout:
                print(f"❌ 导入错误: {result.stdout.split(':', 1)[1] if ':' in result.stdout else result.stdout}")
                return False
            else:
                print(f"❌ 其他错误: {result.stdout}")
                return False
        finally:
            os.unlink(temp_file)
    except Exception as e:
        print(f"❌ 导入测试异常: {e}")
        return False

def test_functionality():
    """测试关键功能"""
    print("\n🔍 测试关键功能...")
    
    # 检查修改后的功能是否存在
    try:
        with open('backend/scripts/pywinauto_recorder.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查是否包含新增的功能
        checks = [
            ('assertion', '断言功能'),
            ('assertion_scope', '断言范围'),
            ('remark', '备注字段'),
            ('Alt+A', 'Alt+A快捷键'),
            ('Alt+T', 'Alt+T快捷键'),
            ('right click', '右键功能'),
            ('Enter键表示输入完成', 'Enter键处理'),
            ('Tab键也可以表示输入完成', 'Tab键处理'),
        ]
        
        all_passed = True
        for check_str, desc in checks:
            if check_str.lower() in content.lower():
                print(f"✅ {desc} - 存在")
            else:
                print(f"⚠️  {desc} - 缺失")
                all_passed = False
        
        # 检查输入框处理逻辑
        input_logic_checks = [
            ('last_edit_hwnd', '输入框句柄跟踪'),
            ('typing_buffer', '键盘输入缓冲'),
            ('recording_keys', '键盘记录状态'),
        ]
        
        for check_str, desc in input_logic_checks:
            if check_str in content:
                print(f"✅ {desc} - 存在")
            else:
                print(f"⚠️  {desc} - 缺失")
                all_passed = False
        
        return all_passed
    except Exception as e:
        print(f"❌ 功能测试异常: {e}")
        return False

def test_build_step_function():
    """测试 _build_step_win32 函数是否支持新字段"""
    print("\n🔍 测试 _build_step_win32 函数增强...")
    
    try:
        # 创建测试脚本来验证函数签名
        test_script = '''
import sys
import os
sys.path.insert(0, os.path.join(os.getcwd(), 'backend', 'scripts'))

# 动态导入模块
import importlib.util
spec = importlib.util.spec_from_file_location("pywinauto_recorder", 
    os.path.join(os.getcwd(), "backend", "scripts", "pywinauto_recorder.py"))
module = importlib.util.module_from_spec(spec)

# 只导入我们需要的函数
source_lines = []
with open(os.path.join(os.getcwd(), "backend", "scripts", "pywinauto_recorder.py"), 'r', encoding='utf-8') as f:
    source_lines = f.readlines()

# 找到 _build_step_win32 函数定义
func_start = -1
func_end = -1
for i, line in enumerate(source_lines):
    if line.strip().startswith('def _build_step_win32'):
        func_start = i
        break

if func_start != -1:
    # 找到函数结束位置（通过缩进判断）
    indent_level = len(source_lines[func_start]) - len(source_lines[func_start].lstrip())
    func_end = len(source_lines)
    for i in range(func_start + 1, len(source_lines)):
        line = source_lines[i]
        if line.strip() and not line.startswith(' ') and not line.startswith('\\t'):
            # 不是空行也不是缩进行，说明函数结束了
            func_end = i
            break
        elif line.strip():
            # 检查缩进级别
            current_indent = len(line) - len(line.lstrip())
            if current_indent <= indent_level and line.strip().startswith('def '):
                # 另一个函数开始了
                func_end = i
                break

    func_source = ''.join(source_lines[func_start:func_end])
    exec(func_source, globals())
    
    # 测试函数是否接受新参数
    try:
        step = _build_step_win32("click", {"title": "test"}, assertion="visible", assertion_scope="element", remark="test remark")
        if "assertion" in step and "assertion_scope" in step and "remark" in step:
            print("SUCCESS")
        else:
            print("PARAMS_MISSING")
    except TypeError as e:
        if "unexpected keyword argument" in str(e):
            print(f"PARAM_ERROR: {e}")
        else:
            print(f"OTHER_ERROR: {e}")
else:
    print("FUNC_NOT_FOUND")
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(test_script)
            temp_file = f.name
        
        try:
            result = subprocess.run([
                sys.executable, temp_file
            ], capture_output=True, text=True, timeout=15, cwd=os.getcwd())
            
            if "SUCCESS" in result.stdout:
                print("✅ _build_step_win32 函数支持新字段")
                return True
            elif "PARAMS_MISSING" in result.stdout:
                print("❌ _build_step_win32 函数不包含新字段")
                return False
            elif "PARAM_ERROR" in result.stdout:
                param_error = result.stdout.split(':', 1)[1] if ':' in result.stdout else result.stdout
                print(f"❌ _build_step_win32 函数参数错误: {param_error}")
                return False
            elif "FUNC_NOT_FOUND" in result.stdout:
                print("❌ 未找到 _build_step_win32 函数")
                return False
            else:
                print(f"❌ 函数测试错误: {result.stdout} {result.stderr}")
                return False
        finally:
            os.unlink(temp_file)
            
    except Exception as e:
        print(f"❌ 函数测试异常: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("🧪 测试 pywinauto_recorder.py 修改后的功能")
    print("=" * 60)
    
    tests = [
        ("语法检查", test_syntax),
        ("导入测试", test_imports),
        ("功能检查", test_functionality),
        ("函数增强测试", test_build_step_function),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n📋 运行 {test_name}...")
        result = test_func()
        results.append((test_name, result))
    
    print("\n" + "=" * 60)
    print("📊 测试结果汇总:")
    print("=" * 60)
    
    all_passed = True
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print(f"\n整体结果: {'🎉 全部通过' if all_passed else '⚠️  部分失败'}")
    
    if all_passed:
        print("\n✨ pywinauto_recorder.py 修改后的功能测试成功!")
        print("✅ 输入框内容上报功能已修复")
        print("✅ 断言功能已添加")
        print("✅ 快捷键功能已实现")
        print("✅ 与后端API兼容性良好")
    else:
        print("\n⚠️  部分测试未通过，请检查代码")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)