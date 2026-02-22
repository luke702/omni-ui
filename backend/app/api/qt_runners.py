"""Qt Runner API: pull tasks, submit logs, screenshots, update status.

Runner 执行步骤时，断言步骤格式如下，供桌面 Agent 实现参考：
- assert_visible: 步骤含 action="assert_visible", selector_qt={ strategy, value }。
  行为：根据 selector_qt（如 UIA）查找控件，若存在且可见则通过，否则上报失败并可将 status 置为 failed。
- assert_text: 步骤含 action="assert_text", selector_qt={ strategy, value }, value="预期文本"（或 assertion 字段）。
  行为：根据 selector_qt 找到控件，取控件文本与 value 比较；相等则通过，否则上报失败。
"""
import os
import sys
import uuid
import subprocess
from datetime import datetime
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt
from werkzeug.datastructures import FileStorage

from app.extensions import db
from app.models import (
    QtExecutionRecord,
    QtExecutionLog,
    QtTestCase,
    QtProject,
    QtScreenshot,
)
from app.utils.response import api_success, api_error
from app.utils.time_utils import get_local_now

ns = Namespace("qt-runners", description="Qt Runner (desktop Agent) API")

# 截图上传：显式接受 multipart/form-data，避免 415
screenshot_parser = ns.parser()
screenshot_parser.add_argument("runner_id", location="form")
screenshot_parser.add_argument("seq", type=int, required=True, location="form")
screenshot_parser.add_argument("file", type=FileStorage, location="files")

# 自动启动 Runner 时使用的 pid 文件路径（backend 根目录下）
def _runner_pid_file():
    backend_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(backend_root, ".qt_runner.pid")


def _is_runner_process_alive(pid):
    """检查 pid 对应进程是否仍在运行。"""
    if not pid:
        return False
    try:
        pid = int(pid)
        os.kill(pid, 0)
        return True
    except (ValueError, ProcessLookupError, OSError):
        return False


def _ensure_runner_started():
    """
    若 Qt Runner 未在运行则启动（从当前请求取 BASE_URL 与 Token），返回 (started: bool, message: str)。
    仅 Windows 且存在 scripts/qt_runner.py 时尝试启动。
    """
    if sys.platform != "win32":
        return False, "仅 Windows 支持自动启动 Runner"
    backend_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    script_path = os.path.join(backend_root, "scripts", "qt_runner.py")
    if not os.path.isfile(script_path):
        return False, "未找到 scripts/qt_runner.py"
    auth = request.headers.get("Authorization") or ""
    token = auth[7:].strip() if auth.startswith("Bearer ") else auth.strip()
    if not token:
        return False, "需要登录态（Authorization）"
    base_url = (request.url_root or request.host_url or "").rstrip("/")
    if not base_url:
        return False, "无法获取后端地址"
    pid_file = _runner_pid_file()
    try:
        if os.path.isfile(pid_file):
            with open(pid_file, "r", encoding="utf-8") as f:
                pid = f.read().strip()
            if _is_runner_process_alive(pid):
                return False, "Runner 已在运行"
            else:
                # 进程不存在，删除过期的 pid 文件
                try:
                    os.remove(pid_file)
                except Exception:
                    pass
    except Exception:
        pass
    env = os.environ.copy()
    env["QT_RUNNER_BASE_URL"] = base_url
    env["QT_RUNNER_TOKEN"] = token
    creationflags = 0
    if sys.platform == "win32":
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
    try:
        p = subprocess.Popen(
            [sys.executable, script_path],
            cwd=backend_root,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )
        try:
            with open(pid_file, "w", encoding="utf-8") as f:
                f.write(str(p.pid))
        except Exception:
            pass
        return True, "Runner 已启动"
    except Exception as e:
        return False, str(e)


def _org_id():
    return get_jwt().get("org_id")


def _record_for_org(rec_id):
    try:
        rid = uuid.UUID(rec_id)
    except (ValueError, TypeError):
        return None, "Invalid id"
    rec = db.session.get(QtExecutionRecord, rid)
    if not rec or str(rec.org_id) != str(_org_id()):
        return None, "Not found"
    return rec, None


def _record_by_id(rec_id):
    """仅通过ID获取执行记录，不验证org_id（用于runner更新状态）"""
    try:
        rid = uuid.UUID(rec_id)
    except (ValueError, TypeError):
        return None, "Invalid id"
    rec = db.session.get(QtExecutionRecord, rid)
    if not rec:
        return None, "Not found"
    return rec, None


@ns.route("/ensure")
class QtRunnerEnsure(Resource):
    @jwt_required()
    def post(self):
        """执行 Qt 用例前调用：若 Runner 未在运行则自动启动（仅 Windows），已运行则跳过。"""
        started, message = _ensure_runner_started()
        return api_success({"started": started, "message": message})


@ns.route("/tasks")
class QtRunnerTasks(Resource):
    @jwt_required()
    def get(self):
        """Pull pending Qt executions for Runner. Returns list of { execution_id, testcase, project }.
        注意：返回任务时会立即将其状态从pending改为running，防止重复执行。
        """
        org = _org_id()
        runner_id = request.args.get("runner_id", "").strip()
        pending = (
            QtExecutionRecord.query.filter_by(org_id=org, status="pending")
            .order_by(QtExecutionRecord.created_at.asc())
            .limit(1)  # 每次只返回一个任务
            .all()
        )
        out = []
        for rec in pending:
            # 关键：立即标记为running，防止其他runner重复拉取
            rec.status = "running"
            rec.runner_id = runner_id or rec.runner_id
            rec.start_time = rec.start_time or get_local_now()
            db.session.commit()
            
            tc = db.session.get(QtTestCase, rec.qt_testcase_id)
            proj = db.session.get(QtProject, tc.qt_project_id) if tc else None
            
            task_data = {
                "execution_id": str(rec.id),
                "execution_mode": rec.execution_mode or "traditional",  # 添加执行模式
                "fast_mode": bool(rec.fast_mode),  # 快速执行模式
                "step_delay": float(rec.step_delay or 1.0),  # 步骤间隔时间
                "testcase": {
                    "id": str(tc.id),
                    "name": tc.name,
                    "steps": tc.steps or [],
                    "prompt_config": tc.prompt_config,
                    "org_id": str(tc.org_id),
                } if tc else None,
                "project": {
                    "id": str(proj.id),
                    "app_path": proj.app_path,
                    "app_args": proj.app_args or None,
                    "working_dir": proj.working_dir or None,
                    "org_id": str(proj.org_id),
                } if proj else None,
            }
            
            # AI模式时添加AI配置
            if rec.execution_mode == "ai" and proj:
                task_data["project"]["openai_base_url"] = proj.openai_base_url or None
                task_data["project"]["api_key"] = proj.api_key  # 通过属性访问会自动解密
            
            out.append(task_data)
        return api_success(out)


@ns.route("/executions/<string:execution_id>/logs")
class QtRunnerExecutionLogs(Resource):
    @jwt_required()
    def post(self, execution_id):
        """Runner: submit execution logs. Body: { logs: [ { seq, level, message, tool?, timestamp? } ], runner_id? }."""
        rec, err = _record_by_id(execution_id)  # 使用_record_by_id，不验证org_id
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        runner_id = (data.get("runner_id") or "").strip()
        if runner_id and not rec.runner_id:
            rec.runner_id = runner_id
            if rec.status == "pending":
                rec.status = "running"
                rec.start_time = get_local_now()
        logs = data.get("logs")
        if not isinstance(logs, list):
            return api_error("logs array required"), 400
        
        # 获取已存在的日志seq，用于去重
        existing_seqs = set(
            r[0] for r in 
            QtExecutionLog.query.filter_by(qt_execution_id=rec.id)
            .with_entities(QtExecutionLog.seq)
            .all()
        )
        
        added_count = 0
        for item in logs:
            seq = item.get("seq", 0)
            
            # 去重：跳过已存在的seq
            if seq in existing_seqs:
                continue
            
            level = (item.get("level") or "INFO").strip()[:20]
            message = (item.get("message") or " ")[:10000]
            tool = (item.get("tool") or "").strip()[:100] or None
            ts = item.get("timestamp")
            if ts:
                try:
                    ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except Exception:
                    ts = get_local_now()
            else:
                ts = get_local_now()
            entry = QtExecutionLog(
                qt_execution_id=rec.id,
                seq=seq,
                level=level,
                message=message,
                tool=tool,
                detail=item.get("detail"),
                timestamp=ts,
            )
            db.session.add(entry)
            existing_seqs.add(seq)  # 添加到已存在集合
            added_count += 1
        db.session.commit()
        return api_success({"count": added_count})


@ns.route("/executions/<string:execution_id>/screenshots")
class QtRunnerExecutionScreenshots(Resource):
    @jwt_required()
    @ns.expect(screenshot_parser)
    def post(self, execution_id):
        """Runner: upload screenshot for step. Multipart: runner_id, seq, file (image)."""
        rec, err = _record_by_id(execution_id)  # 使用_record_by_id，不验证org_id
        if err:
            return api_error(err), 404
        args = screenshot_parser.parse_args()
        runner_id = (args.get("runner_id") or "").strip()
        if runner_id and not rec.runner_id:
            rec.runner_id = runner_id
            if rec.status == "pending":
                rec.status = "running"
                rec.start_time = get_local_now()
        seq = args.get("seq")
        if seq is None:
            return api_error("seq required"), 400
        try:
            seq = int(seq)
        except (TypeError, ValueError):
            return api_error("seq must be integer"), 400
        backend_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        base_dir = os.path.join(backend_root, "static", "qt_executions")
        os.makedirs(base_dir, exist_ok=True)
        rel_path = os.path.join(str(rec.id), f"{seq}.png")
        full_path = os.path.join(base_dir, rel_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        f = args.get("file")
        if f and f.filename:
            f.save(full_path)
            file_path = rel_path
        else:
            data = request.get_json(silent=True) or request.form or {}
            file_path = (data.get("file_path") or "").strip()
            if not file_path:
                return api_error("file or file_path required"), 400
        shot = QtScreenshot(qt_execution_id=rec.id, seq=seq, file_path=file_path)
        db.session.add(shot)
        db.session.commit()
        return api_success({"seq": seq, "file_path": file_path}), 201


@ns.route("/executions/<string:execution_id>")
class QtRunnerExecutionUpdate(Resource):
    @jwt_required()
    def patch(self, execution_id):
        """Runner: update execution status. Body: { status, error_message?, end_time?, runner_id?, video_url? }."""
        rec, err = _record_by_id(execution_id)  # 使用_record_by_id，不验证org_id
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        runner_id = (data.get("runner_id") or "").strip()
        if runner_id:
            rec.runner_id = runner_id
        status = (data.get("status") or "").strip()
        if status in ("running", "passed", "failed", "cancelled"):
            rec.status = status
        if data.get("error_message") is not None:
            rec.error_message = (data.get("error_message") or "").strip() or None
        if data.get("video_url") is not None:
            rec.video_url = (data.get("video_url") or "").strip() or None
        if data.get("end_time") is not None:
            try:
                rec.end_time = datetime.fromisoformat(
                    data.get("end_time").replace("Z", "+00:00")
                )
            except Exception:
                rec.end_time = get_local_now()
        elif status in ("passed", "failed", "cancelled"):
            rec.end_time = rec.end_time or get_local_now()
        db.session.commit()
        return api_success({"id": str(rec.id), "status": rec.status})
