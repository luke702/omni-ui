"""测试日志配置脚本."""
import os
import sys
from pathlib import Path

# 添加 backend 到路径
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

try:
    from app import create_app
    
    print("创建 Flask 应用...")
    app = create_app()
    
    print("\n测试日志功能...")
    with app.app_context():
        app.logger.debug("这是 DEBUG 级别日志")
        app.logger.info("这是 INFO 级别日志")
        app.logger.warning("这是 WARNING 级别日志")
        app.logger.error("这是 ERROR 级别日志")
    
    print("\n✅ 日志测试完成！")
    print(f"日志文件位置: {Path(__file__).parent.parent / 'logs'}")
    print("\n请检查以下文件：")
    print("  - logs/app.log")
    print("  - logs/error.log")
    
except Exception as e:
    print(f"❌ 测试失败: {e}")
    import traceback
    traceback.print_exc()
