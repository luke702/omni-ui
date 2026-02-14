"""按名称执行测试用例。用法: python scripts/run_testcase_by_name.py [用例名称]
   可选环境变量: ADMIN_EMAIL, ADMIN_PASSWORD（默认 admin@admin.com / Aa123456）"""
import os
import sys

# 加载 backend .env
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(backend_dir, ".env"))
except Exception:
    pass

import requests
import time

BASE = os.getenv("API_BASE", "http://127.0.0.1:5001/api/v1")
NAME = (sys.argv[1] if len(sys.argv) > 1 else "登陆").strip()
EMAIL = os.getenv("ADMIN_EMAIL", "admin@admin.com")
PASSWORD = os.getenv("ADMIN_PASSWORD", "Aa123456")

# 1. Login
print("1. 登录 API ...")
r = requests.post(BASE + "/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=10)
if r.status_code != 200:
    print("登录失败:", r.status_code, r.text)
    sys.exit(1)
data = r.json()
if data.get("code") != 0:
    print("登录错误:", data.get("message", data))
    print("  请设置环境变量 ADMIN_EMAIL / ADMIN_PASSWORD，或先运行 scripts/seed_admin_and_test.py 创建 admin@admin.com")
    sys.exit(1)
token = data["data"]["token"]
headers = {"Authorization": "Bearer " + token}
print("   登录成功")

# 2. List all test cases (no project filter to find by name)
print("2. 获取测试用例列表 ...")
r = requests.get(BASE + "/testcases", headers=headers, timeout=10)
if r.status_code != 200:
    print("获取用例列表失败:", r.status_code, r.text)
    sys.exit(1)
tclist = r.json().get("data", [])
match = next((t for t in tclist if (t.get("name") or "").strip() == NAME), None)
if not match:
    print(f"   未找到名为【{NAME}】的测试用例。当前用例: {[t.get('name') for t in tclist[:10]]}")
    sys.exit(1)
tcid = match["id"]
print(f"   找到用例: {match.get('name')} (id={tcid})")

# 3. Execute
print("3. 触发执行 ...")
r = requests.post(BASE + "/testcases/" + tcid + "/execute", headers=headers, timeout=15)
if r.status_code != 200:
    print("执行请求失败:", r.status_code, r.text)
    sys.exit(1)
data = r.json()
if data.get("code") != 0:
    print("执行返回错误:", data)
    sys.exit(1)
exid = data.get("data", {}).get("execution_id")
if not exid:
    print("未返回 execution_id:", data)
    sys.exit(1)
print(f"   执行已提交，execution_id: {exid}")

# 4. Poll execution status
print("4. 等待执行结果（轮询 5 次，每次 3 秒）...")
for i in range(5):
    time.sleep(3)
    r = requests.get(BASE + "/executions/" + exid, headers=headers, timeout=10)
    if r.status_code != 200:
        print(f"   第{i+1}次查询失败: {r.status_code}")
        continue
    info = r.json().get("data", {})
    status = info.get("status", "?")
    print(f"   状态: {status}")
    if status in ("passed", "failed", "cancelled"):
        if status == "failed":
            print("   错误信息:", info.get("error_message", ""))
        print(f"\n执行详情: http://localhost:5173/executions/{exid}")
        sys.exit(0 if status == "passed" else 1)
print("   超时未结束，请在前台查看执行详情: http://localhost:5173/executions/" + exid)
sys.exit(0)
