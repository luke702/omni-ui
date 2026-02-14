"""验证执行后日志和截图是否有内容：创建最小用例 -> 执行 -> 拉取详情与 logs -> 断言。"""
import os
import sys
import time

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(backend_dir, ".env"))
except Exception:
    pass

import requests

BASE = os.getenv("API_BASE", "http://127.0.0.1:5001/api/v1")
EMAIL = os.getenv("ADMIN_EMAIL", "admin@admin.com")
PASSWORD = os.getenv("ADMIN_PASSWORD", "Aa123456")


def main():
    print("1. 登录 ...")
    r = requests.post(BASE + "/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=10)
    if r.status_code != 200 or r.json().get("code") != 0:
        print("登录失败:", r.status_code, r.text)
        return 1
    token = r.json()["data"]["token"]
    headers = {"Authorization": "Bearer " + token}

    print("2. 获取或创建项目 ...")
    r = requests.get(BASE + "/projects", headers=headers, timeout=10)
    if r.status_code != 200:
        print("获取项目失败:", r.status_code)
        return 1
    projects = r.json().get("data", [])
    if not projects:
        print("请先在界面创建至少一个项目")
        return 1
    pid = projects[0]["id"]

    print("3. 创建临时测试用例（navigate + 一步）...")
    steps = [
        {"action": "navigate", "selector": None, "value": "https://www.example.com", "assertion": None, "ai_assertion": None},
    ]
    r = requests.post(
        BASE + "/testcases",
        json={"name": "_tmp_verify_logs_screenshots", "project_id": pid, "steps": steps},
        headers=headers,
        timeout=10,
    )
    if r.status_code not in (200, 201):
        print("创建用例失败:", r.status_code, r.text)
        return 1
    tcid = r.json().get("data", {}).get("id")
    if not tcid:
        print("未返回用例 id:", r.json())
        return 1

    print("4. 触发执行 ...")
    r = requests.post(BASE + "/testcases/" + tcid + "/execute", headers=headers, timeout=15)
    if r.status_code != 200:
        print("执行请求失败:", r.status_code, r.text)
        return 1
    exid = r.json().get("data", {}).get("execution_id")
    if not exid:
        print("未返回 execution_id:", r.json())
        return 1
    print("   execution_id:", exid)

    print("5. 等待 15 秒后拉取执行详情与日志 ...")
    time.sleep(15)

    r = requests.get(BASE + "/executions/" + exid, headers=headers, timeout=10)
    if r.status_code != 200:
        print("获取执行详情失败:", r.status_code)
        return 1
    detail = r.json().get("data", {})
    status = detail.get("status")
    screenshots = detail.get("screenshots") or []
    print("   状态:", status, "  截图数:", len(screenshots))

    r = requests.get(BASE + "/executions/" + exid + "/logs", headers=headers, params={"per_page": 100}, timeout=10)
    if r.status_code != 200:
        print("获取日志失败:", r.status_code)
        return 1
    log_data = r.json().get("data", {})
    items = log_data.get("items", [])
    print("   日志条数:", len(items))
    for i, log in enumerate(items[:5]):
        print("     ", log.get("seq"), log.get("level"), log.get("tool"), (log.get("message") or "")[:50])

    # 断言
    ok = True
    if len(items) == 0:
        print("失败: 日志条数为 0")
        ok = False
    else:
        print("通过: 日志有内容")
    if status not in ("passed", "failed"):
        print("提示: 执行可能仍在进行，状态为", status)
    if len(screenshots) == 0 and status in ("passed", "failed"):
        print("失败: 截图数为 0（执行已结束应有截图）")
        ok = False
    else:
        if screenshots:
            print("通过: 截图有内容")

    # 删除临时用例
    requests.delete(BASE + "/testcases/" + tcid, headers=headers, timeout=5)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
