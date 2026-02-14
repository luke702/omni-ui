# Create project, login testcase and execute. Reuse if exists.
import requests

BASE = "http://127.0.0.1:5001/api/v1"

# 1. Login
r = requests.post(BASE + "/auth/login", json={"email": "admin@admin.com", "password": "Aa123456"}, timeout=10)
if r.status_code != 200:
    print("Login failed:", r.status_code, r.text)
    exit(1)
data = r.json()
if data.get("code") != 0:
    print("Login error:", data)
    exit(1)
token = data["data"]["token"]
headers = {"Authorization": "Bearer " + token}
print("Login OK")

# 2. Get or create project
r = requests.get(BASE + "/projects", headers=headers, timeout=10)
if r.status_code != 200:
    print("List projects failed:", r.status_code)
    exit(1)
plist = r.json().get("data", [])
pid = next((p["id"] for p in plist if "192.168.8.90:7788" in p.get("url", "") or "AdminCMS" in p.get("name", "")), None)

if not pid:
    project = {
        "name": "AdminCMS-7788",
        "url": "http://192.168.8.90:7788",
        "login_url": "http://192.168.8.90:7788",
        "username": "comen",
        "password": "@AdminCMS",
        "username_selector": "input[name='username'], input[type='text']",
        "password_selector": "input[name='password'], input[type='password']",
        "submit_selector": "button[type='submit'], input[type='submit'], .el-button--primary",
    }
    r = requests.post(BASE + "/projects", json=project, headers=headers, timeout=10)
    if r.status_code not in (200, 201):
        print("Create project failed:", r.status_code, r.text)
        exit(1)
    pid = r.json().get("data", {}).get("id")
if not pid:
    print("No project id")
    exit(1)
print("Project id:", pid)

# 3. Get or create testcase
r = requests.get(BASE + "/testcases", params={"project_id": pid}, headers=headers, timeout=10)
if r.status_code != 200:
    print("List testcases failed:", r.status_code)
    exit(1)
tclist = r.json().get("data", [])
tcid = next((t["id"] for t in tclist if "AdminCMS" in t.get("name", "")), None)

if not tcid:
    steps = [
        {"action": "navigate", "selector": None, "value": "http://192.168.8.90:7788", "assertion": None, "ai_assertion": None},
        {"action": "login", "selector": None, "value": None, "assertion": None, "ai_assertion": None},
    ]
    r = requests.post(
        BASE + "/testcases",
        json={"name": "Login AdminCMS", "project_id": pid, "steps": steps},
        headers=headers,
        timeout=10,
    )
    if r.status_code not in (200, 201):
        print("Create testcase failed:", r.status_code, r.text)
        exit(1)
    tcid = r.json().get("data", {}).get("id")
if not tcid:
    print("No testcase id")
    exit(1)
print("Testcase id:", tcid)

# 4. Execute
r = requests.post(BASE + "/testcases/" + tcid + "/execute", headers=headers, timeout=10)
if r.status_code != 200:
    print("Execute failed:", r.status_code, r.text)
    exit(1)
exid = r.json().get("data", {}).get("execution_id")
print("Execution id:", exid)
print("View result: http://localhost:5173/executions/" + exid)
