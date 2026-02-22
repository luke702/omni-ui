# -*- coding: utf-8 -*-
"""Qt批量执行API: 创建、列表、详情、更新"""
import uuid
from datetime import datetime
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt

from app.extensions import db
from app.models import QtBatchRun, QtBatchRunItem, QtTestCase
from app.utils.response import api_success, api_error

ns = Namespace("qt-batch-runs", description="Qt批量执行记录")


def _org_id():
    return get_jwt().get("org_id")


def _parse_dt(s):
    """解析 ISO 时间字符串，支持 Z 后缀（兼容前端 JS 的 toISOString）"""
    if s is None or s == "":
        return None
    if isinstance(s, datetime):
        return s
    s = str(s).strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


@ns.route("")
class QtBatchRunList(Resource):
    @jwt_required()
    def get(self):
        """获取Qt批量执行记录列表"""
        org = _org_id()
        project_id = request.args.get("qt_project_id")
        
        q = QtBatchRun.query.filter_by(org_id=org)
        if project_id:
            try:
                q = q.filter_by(qt_project_id=uuid.UUID(project_id))
            except ValueError:
                pass
        
        runs = q.order_by(QtBatchRun.created_at.desc()).limit(50).all()
        return api_success([run.to_dict() for run in runs])
    
    @jwt_required()
    def post(self):
        """创建Qt批量执行记录"""
        org = _org_id()
        data = request.get_json() or {}
        
        project_id = data.get("qt_project_id")
        project_name = data.get("project_name", "")
        strategy = data.get("strategy", "stop")
        execution_mode = data.get("execution_mode", "traditional")  # traditional | ai
        
        if not project_id:
            return api_error("qt_project_id required"), 400
        
        try:
            project_id = uuid.UUID(project_id)
        except ValueError:
            return api_error("Invalid qt_project_id"), 400
        
        run = QtBatchRun(
            org_id=uuid.UUID(org),
            qt_project_id=project_id,
            project_name=project_name,
            strategy=strategy,
            execution_mode=execution_mode,
            status="running",
        )
        db.session.add(run)
        db.session.commit()
        
        return api_success(run.to_dict())


@ns.route("/<string:run_id>")
class QtBatchRunDetail(Resource):
    @jwt_required()
    def get(self, run_id):
        """获取Qt批量执行记录详情"""
        org = _org_id()
        
        try:
            rid = uuid.UUID(run_id)
        except ValueError:
            return api_error("Invalid id"), 400
        
        run = db.session.get(QtBatchRun, rid)
        if not run or str(run.org_id) != str(org):
            return api_error("Not found"), 404
        
        items = [item.to_dict() for item in run.items.order_by(QtBatchRunItem.created_at)]
        result = run.to_dict()
        result["items"] = items
        
        return api_success(result)
    
    @jwt_required()
    def put(self, run_id):
        """更新Qt批量执行记录"""
        org = _org_id()
        data = request.get_json() or {}
        
        try:
            rid = uuid.UUID(run_id)
        except ValueError:
            return api_error("Invalid id"), 400
        
        run = db.session.get(QtBatchRun, rid)
        if not run or str(run.org_id) != str(org):
            return api_error("Not found"), 404
        
        # 更新字段
        if "status" in data:
            run.status = data["status"]
        if "end_time" in data:
            run.end_time = datetime.fromisoformat(data["end_time"]) if isinstance(data["end_time"], str) else data["end_time"]
        if "total_count" in data:
            run.total_count = data["total_count"]
        if "passed_count" in data:
            run.passed_count = data["passed_count"]
        if "failed_count" in data:
            run.failed_count = data["failed_count"]
        
        # 更新 items：先删除旧项再写入新项（与 batch_runs 一致，保证开始时间/结束时间/错误信息被正确覆盖）
        items_data = data.get("items", [])
        if items_data is not None and isinstance(items_data, list):
            QtBatchRunItem.query.filter_by(batch_run_id=rid).delete()
            for item_data in items_data:
                testcase_id = item_data.get("testcase_id") or item_data.get("qt_testcase_id")
                if not testcase_id:
                    continue
                try:
                    testcase_id = uuid.UUID(testcase_id)
                except (ValueError, TypeError):
                    continue
                execution_id = None
                if item_data.get("execution_id"):
                    try:
                        execution_id = uuid.UUID(str(item_data["execution_id"]))
                    except (ValueError, TypeError):
                        pass
                item = QtBatchRunItem(
                    batch_run_id=rid,
                    qt_testcase_id=testcase_id,
                    testcase_name=item_data.get("testcase_name", ""),
                    execution_id=execution_id,
                    status=item_data.get("status", "pending") or "pending",
                    error_message=item_data.get("error_message"),
                    start_time=_parse_dt(item_data.get("start_time")),
                    end_time=_parse_dt(item_data.get("end_time")),
                )
                db.session.add(item)
        
        db.session.commit()
        return api_success(run.to_dict())


@ns.route("/<string:run_id>/items")
class QtBatchRunItems(Resource):
    @jwt_required()
    def post(self, run_id):
        """添加批量执行项"""
        org = _org_id()
        data = request.get_json() or {}
        
        try:
            rid = uuid.UUID(run_id)
        except ValueError:
            return api_error("Invalid id"), 400
        
        run = db.session.get(QtBatchRun, rid)
        if not run or str(run.org_id) != str(org):
            return api_error("Not found"), 404
        
        item = QtBatchRunItem(
            batch_run_id=rid,
            qt_testcase_id=uuid.UUID(data["qt_testcase_id"]) if data.get("qt_testcase_id") else None,
            testcase_name=data.get("testcase_name", ""),
            execution_id=uuid.UUID(data["execution_id"]) if data.get("execution_id") else None,
            status=data.get("status", "pending"),
            error_message=data.get("error_message"),
            start_time=datetime.fromisoformat(data["start_time"]) if data.get("start_time") else None,
            end_time=datetime.fromisoformat(data["end_time"]) if data.get("end_time") else None,
        )
        db.session.add(item)
        db.session.commit()
        
        return api_success(item.to_dict())
