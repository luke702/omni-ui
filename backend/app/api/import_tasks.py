"""Import Tasks API: manage Excel import tasks."""
import os
import tempfile
import uuid
from datetime import datetime
from flask import request, send_file
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt

from app.extensions import db
from app.models import ImportTask, Project, TestCase, Category
from app.models import QtProject, QtTestCase
from app.services.excel_service import ExcelService
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid

ns = Namespace("import-tasks", description="Excel import tasks")


def _org_id():
    return get_jwt().get("org_id")


def _user_id():
    from flask_jwt_extended import get_jwt_identity
    return get_jwt_identity()


@ns.route("")
class ImportTaskList(Resource):
    @jwt_required()
    def get(self):
        """List import tasks."""
        org = _org_id()
        limit = request.args.get("limit", 10, type=int)
        
        tasks = ImportTask.query.filter_by(org_id=org).order_by(
            ImportTask.created_at.desc()
        ).limit(limit).all()
        
        has_running = ImportTask.query.filter_by(
            org_id=org, status="running"
        ).count() > 0
        
        return api_success({
            "tasks": [t.to_dict() for t in tasks],
            "total": len(tasks),
            "has_running_task": has_running
        })

    @jwt_required()
    def post(self):
        """Create and start an import task."""
        org = _org_id()
        user_id = _user_id()
        
        # Check if there's a running task
        running_count = ImportTask.query.filter_by(org_id=org, status="running").count()
        if running_count > 0:
            return api_error("已有导入任务正在运行，请等待完成"), 400
        
        # Get form data
        if 'file' not in request.files:
            return api_error("请上传Excel文件"), 400
        
        file = request.files['file']
        if not file.filename.endswith(('.xlsx', '.xls')):
            return api_error("请上传Excel文件 (.xlsx 或 .xls)"), 400
        
        task_name = request.form.get('name', '').strip() or f"导入任务_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        import_mode = request.form.get('import_mode', 'smart')
        project_id = request.form.get('project_id')
        project_type = request.form.get('project_type', 'web')  # web or qt
        import_options = request.form.get('import_options', '{}')
        
        if not project_id or not is_valid_uuid(project_id):
            return api_error("请选择有效的项目"), 400
        
        # Verify project exists and belongs to org
        if project_type == 'qt':
            project = db.session.get(QtProject, uuid.UUID(project_id))
            if not project or str(project.org_id) != str(org):
                return api_error("Qt项目不存在"), 404
        else:
            project = db.session.get(Project, uuid.UUID(project_id))
            if not project or str(project.org_id) != str(org):
                return api_error("项目不存在"), 404
        
        # Save file temporarily
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, file.filename)
        file.save(file_path)
        
        # Parse import options
        import json
        try:
            options = json.loads(import_options) if isinstance(import_options, str) else import_options
        except:
            options = {}
        
        # Create import task
        task = ImportTask(
            org_id=org,
            name=task_name,
            file_name=file.filename,
            import_mode=import_mode,
            status="pending",
            import_options={
                **options,
                "project_id": project_id,
                "project_type": project_type,
                "file_path": file_path
            }
        )
        db.session.add(task)
        db.session.commit()
        
        # Start import process (synchronous for now, can be made async with Celery)
        try:
            _run_import_task(task, org, project_id, user_id, file_path, options, project_type)
        except Exception as e:
            task.status = "failed"
            task.error_log = [{"error": str(e)}]
            db.session.commit()
        
        return api_success(task.to_dict()), 201


def _run_import_task(task, org_id, project_id, user_id, file_path, options, project_type='web'):
    """Run the import task."""
    task.status = "running"
    task.started_at = datetime.now()
    db.session.commit()
    
    try:
        service = ExcelService(
            file_path=file_path,
            task=task,
            org_id=org_id,
            project_id=project_id,
            created_by=user_id,
            import_options=options,
            project_type=project_type
        )
        
        # Parse Excel
        test_cases, parse_errors = service.parse_excel()
        
        task.total_rows = len(test_cases)
        task.total_batches = 1
        task.current_batch = 1
        
        if parse_errors:
            task.error_log = parse_errors
        
        # Import test cases (Web or Qt)
        if project_type == 'qt':
            success_count, failed_count, import_errors = service.import_qt_testcases(test_cases)
        else:
            success_count, failed_count, import_errors = service.import_testcases(test_cases)
        
        task.processed_rows = len(test_cases)
        task.success_rows = success_count
        task.failed_rows = failed_count
        task.progress_percentage = 100.0
        task.status = "completed"
        task.completed_at = datetime.now()
        task.result_summary = {
            "total": len(test_cases),
            "success": success_count,
            "failed": failed_count
        }
        
        if import_errors:
            task.error_log = (task.error_log or []) + import_errors
        
        db.session.commit()
        
        # Cleanup temp file
        try:
            os.remove(file_path)
        except:
            pass
        
    except Exception as e:
        task.status = "failed"
        task.error_log = [{"error": str(e)}]
        task.completed_at = datetime.now()
        db.session.commit()
        raise


@ns.route("/template")
class ImportTemplate(Resource):
    @jwt_required()
    def get(self):
        """Download Excel import template."""
        try:
            file_path = ExcelService.generate_template()
            return send_file(
                file_path,
                as_attachment=True,
                download_name="测试用例导入模板.xlsx",
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        except Exception as e:
            return api_error(f"生成模板失败: {str(e)}"), 500


@ns.route("/<string:task_id>")
class ImportTaskDetail(Resource):
    @jwt_required()
    def get(self, task_id):
        """Get import task details."""
        org = _org_id()
        
        if not is_valid_uuid(task_id):
            return api_error("Invalid task_id"), 400
        
        task = db.session.get(ImportTask, task_id)
        if not task or str(task.org_id) != str(org):
            return api_error("任务不存在"), 404
        
        return api_success(task.to_dict())


@ns.route("/<string:task_id>/cancel")
class ImportTaskCancel(Resource):
    @jwt_required()
    def post(self, task_id):
        """Cancel an import task."""
        org = _org_id()
        
        if not is_valid_uuid(task_id):
            return api_error("Invalid task_id"), 400
        
        task = db.session.get(ImportTask, task_id)
        if not task or str(task.org_id) != str(org):
            return api_error("任务不存在"), 404
        
        if task.status != "running":
            return api_error("只能取消运行中的任务"), 400
        
        task.status = "cancelled"
        task.completed_at = datetime.now()
        db.session.commit()
        
        return api_success({"message": "任务已取消"})


@ns.route("/export")
class ExportTestCases(Resource):
    @jwt_required()
    def get(self):
        """Export test cases to Excel file."""
        org = _org_id()
        
        # Get project_id from query params (optional)
        project_id = request.args.get("project_id")
        
        # Build query
        query = TestCase.query.filter_by(org_id=org)
        
        if project_id and is_valid_uuid(project_id):
            project = db.session.get(Project, project_id)
            if project and str(project.org_id) == str(org):
                query = query.filter_by(project_id=project_id)
                project_name = project.name
            else:
                return api_error("项目不存在"), 404
        else:
            project_name = ""
        
        # Get test cases
        test_cases = query.order_by(TestCase.created_at.desc()).all()
        
        if not test_cases:
            return api_error("没有可导出的用例"), 400
        
        # Format test cases for export
        cases_data = []
        for tc in test_cases:
            # Get category name
            category_name = ""
            if tc.category_id:
                category = db.session.get(Category, tc.category_id)
                category_name = category.name if category else ""
            
            cases_data.append({
                "name": tc.name,
                "remark": tc.remark or "",
                "steps": tc.steps or [],
                "category_name": category_name,
                "tags": tc.tags or []
            })
        
        try:
            file_path = ExcelService.export_testcases(cases_data, project_name)
            return send_file(
                file_path,
                as_attachment=True,
                download_name=os.path.basename(file_path),
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        except Exception as e:
            return api_error(f"导出失败: {str(e)}"), 500


@ns.route("/export-qt")
class ExportQtTestCases(Resource):
    @jwt_required()
    def get(self):
        """Export Qt test cases to Excel file."""
        org = _org_id()
        
        from app.models import QtTestCase, QtProject
        
        # Get project_id from query params (optional)
        project_id = request.args.get("qt_project_id") or request.args.get("project_id")
        
        # Build query
        query = QtTestCase.query.filter_by(org_id=org)
        
        if project_id and is_valid_uuid(project_id):
            project = db.session.get(QtProject, project_id)
            if project and str(project.org_id) == str(org):
                query = query.filter_by(qt_project_id=project_id)
                project_name = project.name
            else:
                return api_error("项目不存在"), 404
        else:
            project_name = ""
        
        # Get test cases
        test_cases = query.order_by(QtTestCase.created_at.desc()).all()
        
        if not test_cases:
            return api_error("没有可导出的用例"), 400
        
        # Format test cases for export
        cases_data = []
        for tc in test_cases:
            cases_data.append({
                "name": tc.name,
                "remark": tc.remark or "",
                "steps": tc.steps or []
            })
        
        try:
            file_path = ExcelService.export_qt_testcases(cases_data, project_name)
            return send_file(
                file_path,
                as_attachment=True,
                download_name=os.path.basename(file_path),
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        except Exception as e:
            return api_error(f"导出失败: {str(e)}"), 500
