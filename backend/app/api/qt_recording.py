"""Qt recording API: sessions, steps, stop, convert."""
import copy
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime

from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity

from app.extensions import db
from app.models import QtProject, QtRecordingSession, QtTestCase
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid
from app.utils.qt_validators import validate_qt_steps
from app.utils.time_utils import get_local_now

ns = Namespace("qt-recording", description="Qt Spy recording sessions")

MAX_DELAY_BEFORE_MS = 10000


def _org_id():
    return get_jwt().get("org_id")


def _session_for_org(session_id: str):
    if not is_valid_uuid(session_id):
        return None, "Invalid session id"
    sess = db.session.get(QtRecordingSession, uuid.UUID(session_id))
    if not sess or str(sess.org_id) != str(_org_id()):
        return None, "Not found"
    return sess, None


def _normalize_and_merge(existing_steps: list, new_step: dict) -> list:
    """Merge Qt steps; compute delay_before_ms."""
    steps = list(existing_steps or [])
    action = new_step.get("action")
    selector_qt = new_step.get("selector_qt")
    value = new_step.get("value")
    assertion = new_step.get("assertion")
    assertion_scope = new_step.get("assertion_scope", "element")
    remark = new_step.get("remark")
    ts = new_step.get("timestamp")

    if not action:
        return steps

    if action in ("assert_visible", "assert_text"):
        step = {
            "action": action,
            "selector_qt": selector_qt,
            "value": new_step.get("value") or new_step.get("assertion"),
            "assertion": assertion,
            "assertion_scope": new_step.get("assertion_scope", "element"),
            "remark": new_step.get("remark"),
            "delay_before_ms": 0,
        }
        if new_step.get("content") is not None:
            step["content"] = new_step.get("content")
        if new_step.get("content_value") is not None:
            step["content_value"] = new_step.get("content_value")
        # 保存visual字段
        if new_step.get("visual") is not None:
            step["visual"] = new_step.get("visual")
        if steps:
            last_ts = steps[-1].get("timestamp")
            ts = new_step.get("timestamp")
            if last_ts is not None and ts is not None and ts >= last_ts:
                step["delay_before_ms"] = min(int(ts - last_ts), MAX_DELAY_BEFORE_MS)
        if new_step.get("timestamp") is not None:
            step["timestamp"] = new_step["timestamp"]
        steps.append(step)
        return steps

    if action == "navigate" and steps:
        last = steps[-1]
        if last.get("action") == "navigate" and last.get("value") == value:
            return steps

    if action == "fill" and steps:
        last = steps[-1]
        if last.get("action") == "fill" and _selector_eq(last.get("selector_qt"), selector_qt):
            # 合并时不要用空字符串覆盖已录到的输入内容（避免请求乱序导致 value 被清空）
            new_val = (value if (value is not None and str(value).strip()) else None) or last.get("value")
            last["value"] = new_val if new_val is not None else value
            if ts is not None:
                last["timestamp"] = ts
            if new_step.get("content") is not None:
                last["content"] = new_step.get("content")
            if new_step.get("content_value") is not None:
                last["content_value"] = new_step.get("content_value")
            return steps

    delay_before_ms = 0
    if steps:
        last_ts = steps[-1].get("timestamp")
        if last_ts is not None and ts is not None and ts >= last_ts:
            delay_before_ms = min(int(ts - last_ts), MAX_DELAY_BEFORE_MS)

    step = {
        "action": action,
        "selector_qt": selector_qt,
        "value": value,
        "assertion": assertion,
        "assertion_scope": assertion_scope,
        "remark": remark,
        "delay_before_ms": delay_before_ms,
    }
    if ts is not None:
        step["timestamp"] = ts
    if new_step.get("content") is not None:
        step["content"] = new_step.get("content")
    if new_step.get("content_value") is not None:
        step["content_value"] = new_step.get("content_value")
    # 保存visual字段（截图模板等）
    if new_step.get("visual") is not None:
        step["visual"] = new_step.get("visual")
    steps.append(step)
    return steps


def _selector_eq(a, b):
    """比较两个 selector_qt 是否指向同一控件。
    
    对于Qt应用，点击坐标是区分控件的重要标识，不能忽略。
    """
    if a is b:
        return True
    if not isinstance(a, dict) or not isinstance(b, dict):
        return a == b
    if a.get("strategy") != b.get("strategy"):
        return False
    val_a = a.get("value")
    val_b = b.get("value")
    if val_a is val_b:
        return True
    if not isinstance(val_a, dict) or not isinstance(val_b, dict):
        return val_a == val_b
    
    # 对于Qt应用(win32策略)，点击坐标是关键标识，必须比较
    # 只有非win32策略才忽略动态字段
    strategy = (a.get("strategy") or "").lower()
    if strategy == "win32":
        # win32录制：比较关键字段，包括点击坐标
        # 允许小幅偏差（30像素内认为是同一位置）
        click_a = val_a.get("click_point_screen")
        click_b = val_b.get("click_point_screen")
        if click_a and click_b and len(click_a) >= 2 and len(click_b) >= 2:
            dx = abs(click_a[0] - click_b[0])
            dy = abs(click_a[1] - click_b[1])
            if dx > 30 or dy > 30:
                return False  # 点击位置不同，不是同一控件
        
        # 比较其他字段
        key_fields = ["title", "class_name", "control_id"]
        for k in key_fields:
            if val_a.get(k) != val_b.get(k):
                return False
        return True
    else:
        # UIA录制：忽略动态字段
        ignore_keys = {"click_point_screen", "click_point_rel", "rect", "pid", "timestamp"}
        keys_a = set(val_a.keys()) - ignore_keys
        keys_b = set(val_b.keys()) - ignore_keys
        if keys_a != keys_b:
            return False
        for k in keys_a:
            if val_a.get(k) != val_b.get(k):
                return False
        return True


def _parse_app_args(app_args_str):
    """将项目中的 app_args 字符串解析为命令行参数列表。支持 JSON 数组或空格分隔。"""
    if not app_args_str or not str(app_args_str).strip():
        return []
    s = str(app_args_str).strip()
    if s.startswith("["):
        try:
            out = json.loads(s)
            return [str(x) for x in out] if isinstance(out, list) else []
        except Exception:
            pass
    return s.split()


@ns.route("/sessions")
class QtRecordingSessionList(Resource):
    @jwt_required()
    def post(self):
        """Create Qt recording session. Body: { qt_project_id }."""
        data = request.get_json() or {}
        project_id = data.get("qt_project_id")
        if not project_id:
            return api_error("qt_project_id required"), 400
        if not is_valid_uuid(project_id):
            return api_error("Invalid qt_project_id"), 400
        proj = db.session.get(QtProject, uuid.UUID(project_id))
        if not proj or str(proj.org_id) != str(_org_id()):
            return api_error("Project not found"), 404
        uid = get_jwt_identity()
        sess = QtRecordingSession(
            org_id=_org_id(),
            qt_project_id=proj.id,
            created_by=uuid.UUID(uid) if uid and is_valid_uuid(uid) else None,
            status="recording",
            steps=[],
        )
        db.session.add(sess)
        db.session.commit()

        app_started = False
        app_start_error = None
        app_path = (proj.app_path or "").strip()
        if not app_path:
            app_start_error = "项目未配置目标程序路径（app_path）"
        else:
            path_to_try = os.path.normpath(os.path.expanduser(app_path))
            if not os.path.isabs(path_to_try) and proj.working_dir:
                path_to_try = os.path.normpath(os.path.join((proj.working_dir or "").strip(), app_path))
            if not os.path.isfile(path_to_try):
                app_start_error = f"目标程序不存在或不可访问: {path_to_try}"
            else:
                try:
                    work_dir = (proj.working_dir or "").strip() or os.path.dirname(path_to_try)
                    if work_dir and not os.path.isdir(work_dir):
                        work_dir = os.path.dirname(path_to_try)
                    args_list = _parse_app_args(proj.app_args)
                    creationflags = 0
                    if sys.platform == "win32":
                        creationflags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
                    subprocess.Popen(
                        [path_to_try] + args_list,
                        cwd=work_dir if (work_dir and os.path.isdir(work_dir)) else None,
                        creationflags=creationflags,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    app_started = True
                except Exception as e:
                    app_start_error = str(e) or "启动异常"

        return api_success({
            "session_id": str(sess.id),
            "status": sess.status,
            "app_path": app_path,
            "app_started": app_started,
            "app_start_error": app_start_error,
        }), 201


@ns.route("/sessions/<string:session_id>")
class QtRecordingSessionDetail(Resource):
    @jwt_required()
    def get(self, session_id):
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        proj = db.session.get(QtProject, sess.qt_project_id)
        return api_success({
            "id": str(sess.id),
            "qt_project_id": str(sess.qt_project_id),
            "app_path": (proj.app_path or "").strip() if proj else "",
            "status": sess.status,
            "steps": sess.steps or [],
            "started_at": sess.started_at.isoformat() if sess.started_at else None,
            "stopped_at": sess.stopped_at.isoformat() if sess.stopped_at else None,
        })


@ns.route("/sessions/<string:session_id>/steps")
class QtRecordingSessionSteps(Resource):
    @jwt_required()
    def put(self, session_id):
        """Append or merge steps from Spy. Body: { steps: [ { action, selector_qt?, value?, ... } ] }."""
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        if sess.status != "recording":
            return api_error("Session not recording"), 400
        data = request.get_json() or {}
        new_steps = data.get("steps")
        if not isinstance(new_steps, list):
            return api_error("steps array required"), 400
        current = copy.deepcopy(sess.steps or [])
        for step in new_steps:
            current = _normalize_and_merge(current, step)
        sess.steps = current
        db.session.commit()
        return api_success({"steps_count": len(sess.steps)})


@ns.route("/sessions/<string:session_id>/start-win32-recorder")
class QtRecordingStartWin32Recorder(Resource):
    @jwt_required()
    def post(self, session_id):
        """在本机启动 pywinauto_recorder.py（Win32 录制，不加载 UIA）。仅当后端与录制端同机时有效。"""
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        if sess.status != "recording":
            return api_error("Session not recording"), 400
        data = request.get_json() or {}
        token = (data.get("token") or "").strip()
        target_exe = (data.get("target_exe") or "").strip()
        if not target_exe:
            proj = db.session.get(QtProject, sess.qt_project_id)
            app_path = (proj.app_path or "").strip() if proj else ""
            if app_path:
                target_exe = os.path.basename(app_path)
        if not target_exe:
            target_exe = ""
        base_url = (data.get("base_url") or "").strip() or request.url_root.rstrip("/") or ""
        if not base_url and request.host:
            base_url = (request.scheme or "http") + "://" + request.host
        script_path = None
        script_dir = None
        for rel_dir in [
            os.path.join(os.path.dirname(__file__), "..", "..", "scripts"),
            os.path.join(os.getcwd(), "backend", "scripts"),
            os.path.join(os.getcwd(), "scripts"),
        ]:
            d = os.path.abspath(rel_dir)
            p = os.path.join(d, "pywinauto_recorder.py")
            if os.path.isfile(p):
                script_path = p
                script_dir = d
                break
        if not script_path or not script_dir:
            return api_success({
                "started": False,
                "message": "未找到 pywinauto_recorder.py，请在本机终端执行下方命令",
                "command": _win32_recorder_command(base_url, "<你的Token>", session_id, target_exe),
            })
        if not token:
            return api_success({
                "started": False,
                "message": "请传入 token（与前端登录一致）后再启动录制器，或复制下方命令在本机终端执行",
                "command": _win32_recorder_command(base_url, "<你的Token>", session_id, target_exe),
            })
        python_exe = sys.executable
        cmd = [python_exe, script_path]
        if target_exe:
            cmd.extend(["--target", target_exe])
        cmd.extend(["--api", base_url, token, session_id])
        try:
            creationflags = 0
            if sys.platform == "win32":
                creationflags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            proc = subprocess.Popen(
                cmd,
                cwd=script_dir,
                creationflags=creationflags,
                stdin=subprocess.DEVNULL,
                stdout=None,
                stderr=None,
            )
            # 保存录制器进程PID，用于停止时关闭
            if proc.pid:
                sess.recorder_pid = proc.pid
                db.session.commit()
            return api_success({
                "started": True,
                "message": "Win32 录制器已启动，请在目标窗口内左键点击录制步骤",
                "command": _win32_recorder_command(base_url, "<你的Token>", session_id, target_exe),
                "recorder_pid": proc.pid,
            })
        except Exception as e:
            return api_success({
                "started": False,
                "message": f"启动失败: {e}，请复制下方命令在本机终端执行",
                "command": _win32_recorder_command(base_url, "<你的Token>", session_id, target_exe),
            })


def _win32_recorder_command(base_url, token_placeholder, session_id, target_exe):
    """生成供用户在本机执行的命令；返回给前端时 token 用占位符，不暴露真实 token。"""
    target_arg = f'--target "{target_exe}"' if target_exe else ""
    return f'python backend/scripts/pywinauto_recorder.py {target_arg} --api {base_url} {token_placeholder} {session_id}'.replace("  ", " ").strip()


@ns.route("/sessions/<string:session_id>/stop")
class QtRecordingSessionStop(Resource):
    @jwt_required()
    def post(self, session_id):
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        if sess.status != "recording":
            return api_success({"status": sess.status})
        
        # 关闭录制器进程
        if sess.recorder_pid:
            try:
                import signal
                import os
                os.kill(sess.recorder_pid, signal.SIGTERM)
            except ProcessLookupError:
                pass  # 进程已经不存在
            except Exception as e:
                pass  # 忽略关闭失败
            finally:
                sess.recorder_pid = None
        
        sess.status = "stopped"
        sess.stopped_at = get_local_now()
        db.session.commit()
        return api_success({"status": sess.status})


@ns.route("/sessions/<string:session_id>/convert")
class QtRecordingSessionConvert(Resource):
    @jwt_required()
    def post(self, session_id):
        """Convert recorded steps to Qt test case. Body: { name }."""
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        if not name:
            return api_error("name required"), 400
        raw_steps = sess.steps or []
        steps = copy.deepcopy(raw_steps)
        ok, msg = validate_qt_steps(steps)
        if not ok:
            return api_error(f"Recorded steps invalid: {msg}"), 400
        tc = QtTestCase(
            org_id=sess.org_id,
            qt_project_id=sess.qt_project_id,
            name=name,
            steps=steps,
        )
        db.session.add(tc)
        sess.status = "converted"
        db.session.commit()
        return api_success({"testcase_id": str(tc.id), "steps_count": len(steps)}), 201
