"""Batch runs API: 全部执行记录 - 创建、更新、列表、详情."""
import logging
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt
from datetime import datetime

from app.extensions import db
from app.models import BatchRun, BatchRunItem, Project
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid

logger = logging.getLogger(__name__)
ns = Namespace("batch-runs", description="Batch execution records")


def _org_id():
    return get_jwt().get("org_id")


def _batch_for_org(batch_id):
    if not is_valid_uuid(batch_id):
        return None, "Invalid id"
    b = db.session.get(BatchRun, batch_id)
    if not b or str(b.org_id) != str(_org_id()):
        return None, "Not found"
    return b, None


@ns.route("")
class BatchRunList(Resource):
    @jwt_required()
    def get(self):
        """列表；可选 project_id 筛选。"""
        org = _org_id()
        project_id = request.args.get("project_id")
        q = BatchRun.query.filter_by(org_id=org)
        if project_id and is_valid_uuid(project_id):
            q = q.filter_by(project_id=project_id)
        q = q.order_by(BatchRun.created_at.desc())
        rows = q.limit(100).all()
        return api_success([{
            "id": str(r.id),
            "project_id": str(r.project_id),
            "project_name": r.project_name or "",
            "strategy": r.strategy or "stop",
            "execution_mode": r.execution_mode or "traditional",
            "start_time": r.start_time.isoformat() if r.start_time else None,
            "end_time": r.end_time.isoformat() if r.end_time else None,
            "total_count": r.total_count or 0,
            "passed_count": r.passed_count or 0,
            "failed_count": r.failed_count or 0,
            "status": r.status or "running",
            "created_at": r.created_at.isoformat() if r.created_at else None,
        } for r in rows])

    @jwt_required()
    def post(self):
        """创建一次全部执行记录（开始执行时调用）。Body: project_id, project_name, strategy, execution_mode."""
        data = request.get_json() or {}
        project_id = data.get("project_id")
        project_name = (data.get("project_name") or "").strip() or None
        strategy = (data.get("strategy") or "stop").strip() or "stop"
        execution_mode = (data.get("execution_mode") or "traditional").strip() or "traditional"
        org_id = _org_id()
        
        logger.info(f"[Web批量执行] 创建批量执行: project_id={project_id}, strategy={strategy}, mode={execution_mode}, org_id={org_id}")
        
        if strategy not in ("stop", "skip"):
            strategy = "stop"
        if execution_mode not in ("traditional", "ai"):
            execution_mode = "traditional"
        if not project_id or not is_valid_uuid(project_id):
            logger.warning(f"[Web批量执行] 无效的project_id: {project_id}")
            return api_error("project_id required and must be valid UUID"), 400
        
        proj = db.session.get(Project, project_id)
        if not proj or str(proj.org_id) != str(org_id):
            logger.error(f"[Web批量执行] 项目不存在或无权限: project_id={project_id}")
            return api_error("Project not found"), 404
        
        name = project_name or proj.name or ""
        logger.debug(f"[Web批量执行] 项目信息: name={name}")
        
        batch = BatchRun(
            org_id=org_id,
            project_id=project_id,
            project_name=name,
            strategy=strategy,
            execution_mode=execution_mode,
            status="running",
            total_count=0,
        )
        db.session.add(batch)
        db.session.commit()
        
        logger.info(f"[Web批量执行] 批量执行记录已创建: batch_id={batch.id}, project={name}")
        return api_success({
            "id": str(batch.id),
            "project_id": str(batch.project_id),
            "project_name": batch.project_name,
            "strategy": batch.strategy,
            "execution_mode": batch.execution_mode,
        }, 201)


@ns.route("/<string:batch_id>")
class BatchRunDetail(Resource):
    @jwt_required()
    def get(self, batch_id):
        """详情（含 items），用于报告页。"""
        batch, err = _batch_for_org(batch_id)
        if err:
            return api_error(err), 404
        items = list(batch.items.order_by(BatchRunItem.created_at).all())
        return api_success({
            "id": str(batch.id),
            "project_id": str(batch.project_id),
            "project_name": batch.project_name or "",
            "strategy": batch.strategy or "stop",
            "execution_mode": batch.execution_mode or "traditional",
            "start_time": batch.start_time.isoformat() if batch.start_time else None,
            "end_time": batch.end_time.isoformat() if batch.end_time else None,
            "total_count": batch.total_count or 0,
            "passed_count": batch.passed_count or 0,
            "failed_count": batch.failed_count or 0,
            "status": batch.status or "running",
            "created_at": batch.created_at.isoformat() if batch.created_at else None,
            "items": [{
                "id": str(it.id),
                "testcase_id": str(it.testcase_id) if it.testcase_id else None,
                "testcase_name": it.testcase_name or "",
                "execution_id": str(it.execution_id) if it.execution_id else None,
                "status": it.status or "pending",
                "error_message": it.error_message,
                "start_time": it.start_time.isoformat() if it.start_time else None,
                "end_time": it.end_time.isoformat() if it.end_time else None,
            } for it in items],
        })

    @jwt_required()
    def patch(self, batch_id):
        """更新全部执行结果：status, end_time, total_count, passed_count, failed_count, items."""
        def _parse_dt(s):
            if not s:
                return None
            if isinstance(s, datetime):
                return s
            s = str(s).replace("Z", "+00:00")
            try:
                return datetime.fromisoformat(s)
            except ValueError:
                return None

        batch, err = _batch_for_org(batch_id)
        if err:
            return api_error(err), 404
        data = request.get_json() or {}
        if data.get("status") is not None:
            batch.status = data["status"]
        if data.get("end_time") is not None:
            batch.end_time = _parse_dt(data["end_time"])
        if data.get("total_count") is not None:
            batch.total_count = int(data["total_count"])
        if data.get("passed_count") is not None:
            batch.passed_count = int(data["passed_count"])
        if data.get("failed_count") is not None:
            batch.failed_count = int(data["failed_count"])
        items_data = data.get("items")
        if items_data is not None and isinstance(items_data, list):
            BatchRunItem.query.filter_by(batch_run_id=batch.id).delete()
            for it in items_data:
                entry = BatchRunItem(
                    batch_run_id=batch.id,
                    testcase_id=it.get("testcase_id") if is_valid_uuid(it.get("testcase_id")) else None,
                    testcase_name=(it.get("testcase_name") or "").strip() or "",
                    execution_id=it.get("execution_id") if is_valid_uuid(str(it.get("execution_id") or "")) else None,
                    status=(it.get("status") or "pending").strip() or "pending",
                    error_message=it.get("error_message"),
                    start_time=_parse_dt(it.get("start_time")),
                    end_time=_parse_dt(it.get("end_time")),
                )
                db.session.add(entry)
        db.session.commit()
        return api_success({"id": str(batch.id)})
