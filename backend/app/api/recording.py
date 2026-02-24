"""Recording API (方案A：浏览器扩展录制)."""
import uuid
from datetime import datetime
import io
import os
import zipfile

from flask import request, send_file, current_app
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity

from app.extensions import db
from app.models import Project, RecordingSession, TestCase
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid, validate_steps
from app.utils.time_utils import get_local_now

ns = Namespace("recording", description="Browser extension recording sessions")


def _org_id():
    return get_jwt().get("org_id")


def _user_id():
    return get_jwt_identity()


def _session_for_org(session_id: str):
    if not is_valid_uuid(session_id):
        return None, "Invalid session id"
    sess = db.session.get(RecordingSession, uuid.UUID(session_id))
    if not sess or str(sess.org_id) != str(_org_id()):
        return None, "Not found"
    return sess, None


# 步骤间隔上限（毫秒），避免录制长时间停顿拖慢回放
MAX_DELAY_BEFORE_MS = 10000


def _normalize_and_merge(existing_steps: list, new_step: dict) -> list:
    """Merge/debounce steps so replay is deterministic. 计算并写入 delay_before_ms（录制间隔）."""
    steps = list(existing_steps or [])
    action = new_step.get("action")
    selector = new_step.get("selector")
    value = new_step.get("value")
    assertion = new_step.get("assertion")
    ai_assertion = new_step.get("ai_assertion")
    remark = new_step.get("remark")
    ts = new_step.get("timestamp")

    # Drop invalid empties early
    if not action:
        return steps

    # De-dupe consecutive navigate to same URL
    if action == "navigate" and steps:
        last = steps[-1]
        if last.get("action") == "navigate" and last.get("value") == value:
            return steps

    if action == "fill" and steps:
        last = steps[-1]
        if last.get("action") == "fill" and last.get("selector") == selector:
            last["value"] = value
            if ts is not None:
                last["timestamp"] = ts
            return steps

    # 合并连续同一元素的 click，避免一次点击被录成多条（双击/冒泡/重复上报）
    if action == "click" and selector and steps:
        last = steps[-1]
        if last.get("action") == "click" and last.get("selector") == selector:
            if ts is not None:
                last["timestamp"] = ts
            return steps

    # 计算与上一步的时间间隔（毫秒），供执行时按间隔等待
    delay_before_ms = 0
    if steps:
        last_ts = steps[-1].get("timestamp")
        if last_ts is not None and ts is not None and ts >= last_ts:
            delay_before_ms = min(int(ts - last_ts), MAX_DELAY_BEFORE_MS)

    step = {
        "action": action,
        "selector": selector,
        "value": value,
        "assertion": assertion,
        "ai_assertion": ai_assertion,
        "remark": remark,
        "delay_before_ms": delay_before_ms,
    }
    if ts is not None:
        step["timestamp"] = ts
    steps.append(step)
    return steps


def _steps_with_waits(raw_steps: list) -> list:
    """Insert wait_for_selector before click/fill/assert actions if needed. 透传 delay_before_ms 供执行时按间隔等待."""
    out = []
    for s in raw_steps or []:
        action = s.get("action")
        selector = s.get("selector")
        if action in ("click", "fill", "get_text", "assert_visible", "assert_text", "wait_for_selector"):
            if selector and (not out or not (out[-1].get("action") == "wait_for_selector" and out[-1].get("selector") == selector)):
                out.append({"action": "wait_for_selector", "selector": selector, "value": None, "assertion": None, "ai_assertion": None})
        out.append({
            "action": action,
            "selector": selector if "selector" in s else None,
            "value": s.get("value") if "value" in s else None,
            "assertion": s.get("assertion") if "assertion" in s else None,
            "ai_assertion": s.get("ai_assertion") if "ai_assertion" in s else None,
            "remark": s.get("remark") if "remark" in s else None,
            "delay_before_ms": s.get("delay_before_ms", 0) or 0,
        })
    return out


@ns.route("/extension/download")
class RecordingExtensionDownload(Resource):
    @jwt_required()
    def get(self):
        """Download recorder_extension as a zip for manual browser installation."""
        # repo root: backend/app/api/recording.py -> backend/app/api -> backend/app -> backend -> repo
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        ext_dir = os.path.join(repo_root, "recorder_extension")
        if not os.path.isdir(ext_dir):
            current_app.logger.error("recorder_extension not found: %s", ext_dir)
            return api_error("recorder_extension not found on server"), 404

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for root, _, files in os.walk(ext_dir):
                for fn in files:
                    if fn.startswith("."):
                        continue
                    full = os.path.join(root, fn)
                    rel = os.path.relpath(full, ext_dir).replace("\\", "/")
                    z.write(full, rel)
        buf.seek(0)
        return send_file(
            buf,
            mimetype="application/zip",
            as_attachment=True,
            download_name="recorder_extension.zip",
        )


@ns.route("/sessions")
class RecordingSessionList(Resource):
    @jwt_required()
    def post(self):
        """Create a new recording session. Body: {project_id}. Returns {session_id, start_url}."""
        data = request.get_json() or {}
        project_id = data.get("project_id")
        if not project_id:
            return api_error("project_id required"), 400
        if not is_valid_uuid(project_id):
            return api_error("Invalid project_id"), 400
        proj = db.session.get(Project, uuid.UUID(str(project_id)))
        if not proj or str(proj.org_id) != str(_org_id()):
            return api_error("Project not found"), 404
        url = (proj.login_url or proj.url or "").strip()
        if not url.startswith("http"):
            return api_error("Project url invalid"), 400
        uid = _user_id()
        sess = RecordingSession(org_id=_org_id(), project_id=proj.id, created_by=uid, status="recording", steps=[])
        db.session.add(sess)
        db.session.commit()
        start_url = url + ("&" if "?" in url else "?") + f"__recorder_session={sess.id}"
        return api_success({"session_id": str(sess.id), "start_url": start_url}), 201


@ns.route("/sessions/<string:session_id>")
class RecordingSessionDetail(Resource):
    @jwt_required()
    def get(self, session_id):
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        return api_success({
            "id": str(sess.id),
            "project_id": str(sess.project_id),
            "status": sess.status,
            "steps": sess.steps or [],
            "started_at": sess.started_at.isoformat() if sess.started_at else None,
            "stopped_at": sess.stopped_at.isoformat() if sess.stopped_at else None,
        })


@ns.route("/sessions/<string:session_id>/steps")
class RecordingSessionSteps(Resource):
    @jwt_required()
    def post(self, session_id):
        """Append one step from extension. Body: {action, selector?, value?, assertion?, ai_assertion?}."""
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        if sess.status != "recording":
            return api_error("Session not recording"), 400
        step = request.get_json() or {}
        # allow partial; validate later at conversion time
        sess.steps = _normalize_and_merge(sess.steps or [], step)
        db.session.commit()
        return api_success({"steps_count": len(sess.steps or [])})


@ns.route("/sessions/<string:session_id>/stop")
class RecordingSessionStop(Resource):
    @jwt_required()
    def post(self, session_id):
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        if sess.status != "recording":
            return api_success({"status": sess.status})
        sess.status = "stopped"
        sess.stopped_at = get_local_now()
        db.session.commit()
        return api_success({"status": sess.status})


@ns.route("/sessions/<string:session_id>/convert")
class RecordingSessionConvert(Resource):
    @jwt_required()
    def post(self, session_id):
        """Convert recorded steps into a TestCase. Body: {name}."""
        sess, err = _session_for_org(session_id)
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        if not name:
            return api_error("name required"), 400
        # Build executable steps with waits
        steps = _steps_with_waits(sess.steps or [])
        ok, msg = validate_steps(steps)
        if not ok:
            return api_error(f"Recorded steps invalid: {msg}"), 400
        tc = TestCase(
            org_id=sess.org_id,
            project_id=sess.project_id,
            name=name,
            steps=steps,
            created_by=sess.created_by,
        )
        db.session.add(tc)
        sess.status = "converted"
        db.session.commit()
        return api_success({"testcase_id": str(tc.id), "steps_count": len(steps)}), 201

