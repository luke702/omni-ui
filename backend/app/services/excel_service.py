"""Excel import service for test cases."""
import os
import tempfile
from datetime import datetime
from typing import List, Dict, Any, Tuple
from openpyxl import load_workbook, Workbook

from app.extensions import db
from app.models import TestCase, ImportTask, Category
from app.models import QtTestCase
from app.utils.validators import is_valid_uuid


class ExcelService:
    """Service for importing test cases from Excel files."""

    # Column mappings for standard template
    STANDARD_COLUMNS = {
        "name": ["用例名称", "测试用例名称", "name", "case_name"],
        "remark": ["备注", "用例描述", "remark", "description"],
        "steps": ["步骤", "测试步骤", "steps", "test_steps"],
        "category": ["分类", "用例分类", "category", "category_name"],
        "tags": ["标签", "用例标签", "tags"],
    }

    def __init__(self, file_path: str, task: ImportTask, org_id: str, project_id: str, 
                 created_by: str = None, import_options: Dict = None, project_type: str = 'web'):
        self.file_path = file_path
        self.task = task
        self.org_id = org_id
        self.project_id = project_id
        self.created_by = created_by
        self.import_options = import_options or {}
        self.project_type = project_type
        self.errors = []

    def parse_excel(self) -> Tuple[List[Dict], List[str]]:
        """Parse Excel file and return list of test case data."""
        workbook = load_workbook(self.file_path)
        sheet = workbook.active
        
        # Get header row - use all cells to preserve column indices
        header_row = list(sheet[1])
        headers = [cell.value for cell in header_row]
        
        # Map columns using original indices
        column_map = self._map_columns(headers)
        
        test_cases = []
        errors = []
        
        for row_idx, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            try:
                case_data = self._parse_row(row, column_map, headers, row_idx)
                if case_data:
                    test_cases.append(case_data)
            except Exception as e:
                errors.append(f"第 {row_idx} 行解析错误: {str(e)}")
        
        return test_cases, errors

    def _map_columns(self, headers: List[str]) -> Dict[int, str]:
        """Map column indices to field names."""
        column_map = {}
        for idx, header in enumerate(headers):
            if header is None:
                continue
            header_str = str(header).strip() if header else ""
            if not header_str:
                continue
            # Remove trailing * or other markers
            header_clean = header_str.rstrip("*").strip()
            header_lower = header_clean.lower()
            for field, aliases in self.STANDARD_COLUMNS.items():
                # Match against both original and cleaned header
                if header_lower in [a.lower() for a in aliases] or header_str in aliases:
                    column_map[idx] = field
                    break
        return column_map

    def _parse_row(self, row: tuple, column_map: Dict[int, str], 
                   headers: List[str], row_idx: int) -> Dict[str, Any]:
        """Parse a single row into test case data."""
        case_data = {
            "name": "",
            "remark": "",
            "steps": [],
            "category_name": "",
            "tags": []
        }
        
        for idx, field in column_map.items():
            value = row[idx] if idx < len(row) else None
            if value is None:
                continue
            
            if field == "name":
                case_data["name"] = str(value).strip()
            elif field == "remark":
                case_data["remark"] = str(value).strip()
            elif field == "steps":
                # Parse steps - can be JSON string or numbered list
                steps = self._parse_steps(str(value))
                case_data["steps"] = steps
            elif field == "category":
                case_data["category_name"] = str(value).strip()
            elif field == "tags":
                # Parse tags - comma separated
                tags_str = str(value).strip()
                case_data["tags"] = [t.strip() for t in tags_str.split(",") if t.strip()]
        
        if not case_data["name"]:
            raise ValueError("用例名称不能为空")
        
        return case_data

    def _parse_steps(self, steps_str: str) -> List[Dict]:
        """Parse steps string into step list.
        
        Supports various formats:
        - Numbered list: "1. 打开页面\n2. 点击按钮"
        - Bullet list: "- 打开页面\n- 点击按钮"
        - Simple lines: "打开页面\n点击按钮"
        """
        steps = []
        lines = steps_str.strip().split("\n")
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            import re
            
            # Try to parse numbered format: "1. action" or "1、action" or "1 action"
            match = re.match(r"^(\d+)[.、\s]+(.+)$", line)
            if match:
                step_content = match.group(2).strip()
            else:
                # Try to parse bullet format: "- action" or "* action"
                match = re.match(r"^[-*]\s*(.+)$", line)
                if match:
                    step_content = match.group(1).strip()
                else:
                    step_content = line
            
            if not step_content:
                continue
            
            # Detect action type from content
            step_content_lower = step_content.lower()
            
            # Navigate action
            if any(kw in step_content_lower for kw in ['打开', '导航', '访问', '进入', 'open', 'navigate', 'goto', 'visit']):
                # Try to extract URL
                url_match = re.search(r'(https?://[^\s]+|www\.[^\s]+)', step_content)
                url = url_match.group(1) if url_match else ""
                steps.append({
                    "action": "navigate",
                    "remark": step_content,
                    "selector": "",
                    "value": url,
                    "url": url
                })
            # Click action
            elif any(kw in step_content_lower for kw in ['点击', '按下', 'click', 'tap', 'press']):
                steps.append({
                    "action": "click",
                    "remark": step_content,
                    "selector": "",
                    "value": ""
                })
            # Fill/input action
            elif any(kw in step_content_lower for kw in ['输入', '填写', '填入', 'type', 'input', 'fill', 'enter']):
                # Try to extract value after quotes or keywords
                value_match = re.search(r'["\'「『]([^"\'」』]+)["\'」』]', step_content)
                value = value_match.group(1) if value_match else ""
                steps.append({
                    "action": "fill",
                    "remark": step_content,
                    "selector": "",
                    "value": value
                })
            # Assertion action
            elif any(kw in step_content_lower for kw in ['断言', '验证', '检查', '确认', 'assert', 'verify', 'check', 'expect']):
                steps.append({
                    "action": "assert_text",
                    "remark": step_content,
                    "selector": "",
                    "value": "",
                    "assertion": step_content
                })
            # Wait action
            elif any(kw in step_content_lower for kw in ['等待', '暂停', 'wait', 'sleep', 'pause']):
                # Try to extract wait time
                time_match = re.search(r'(\d+)\s*(秒|ms|millisecond|second)', step_content_lower)
                wait_ms = 1000
                if time_match:
                    num = int(time_match.group(1))
                    unit = time_match.group(2)
                    if unit in ['秒', 'second', 'seconds']:
                        wait_ms = num * 1000
                    else:
                        wait_ms = num
                steps.append({
                    "action": "wait",
                    "remark": step_content,
                    "selector": "",
                    "value": str(wait_ms),
                    "wait_ms": wait_ms
                })
            else:
                # Default: use AI-executable step format
                # This will be handled by AI agent during execution
                steps.append({
                    "action": "ai_action",
                    "remark": step_content,
                    "selector": "",
                    "value": "",
                    "ai_instruction": step_content
                })
        
        return steps

    def import_testcases(self, test_cases: List[Dict]) -> Tuple[int, int, List[str]]:
        """Import parsed test cases into database."""
        success_count = 0
        failed_count = 0
        errors = []
        
        # Get or create default category
        default_category_id = self.import_options.get("category_id")
        
        for idx, case_data in enumerate(test_cases, start=1):
            try:
                # Resolve category
                category_id = default_category_id
                if case_data.get("category_name") and not category_id:
                    category = Category.query.filter_by(
                        org_id=self.org_id,
                        name=case_data["category_name"]
                    ).first()
                    if category:
                        category_id = str(category.id)
                
                # Create test case
                testcase = TestCase(
                    org_id=self.org_id,
                    project_id=self.project_id,
                    name=case_data["name"],
                    remark=case_data.get("remark", ""),
                    steps=case_data.get("steps", []),
                    category_id=category_id if is_valid_uuid(category_id) else None,
                    tags=case_data.get("tags", []),
                    created_by=self.created_by
                )
                db.session.add(testcase)
                success_count += 1
                
            except Exception as e:
                failed_count += 1
                errors.append(f"用例 '{case_data.get('name', '未知')}' 导入失败: {str(e)}")
        
        db.session.commit()
        return success_count, failed_count, errors

    def import_qt_testcases(self, test_cases: List[Dict]) -> Tuple[int, int, List[str]]:
        """Import parsed test cases into Qt database."""
        success_count = 0
        failed_count = 0
        errors = []
        
        for idx, case_data in enumerate(test_cases, start=1):
            try:
                # Create Qt test case (QtTestCase uses qt_project_id, no category/tags/created_by)
                testcase = QtTestCase(
                    org_id=self.org_id,
                    qt_project_id=self.project_id,
                    name=case_data["name"],
                    remark=case_data.get("remark", ""),
                    steps=case_data.get("steps", [])
                )
                db.session.add(testcase)
                success_count += 1
                
            except Exception as e:
                failed_count += 1
                errors.append(f"用例 '{case_data.get('name', '未知')}' 导入失败: {str(e)}")
        
        db.session.commit()
        return success_count, failed_count, errors

    def update_task_progress(self, processed: int, total: int, success: int, failed: int):
        """Update import task progress."""
        self.task.processed_rows = processed
        self.task.total_rows = total
        self.task.success_rows = success
        self.task.failed_rows = failed
        self.task.progress_percentage = round((processed / total * 100), 2) if total > 0 else 0
        db.session.commit()

    @staticmethod
    def generate_template() -> str:
        """Generate Excel template file and return file path."""
        wb = Workbook()
        ws = wb.active
        ws.title = "测试用例导入模板"
        
        # Headers
        headers = ["用例名称", "用例描述", "测试步骤", "分类", "标签"]
        ws.append(headers)
        
        # Example row
        example = [
            "登录功能测试",
            "测试用户登录功能是否正常",
            "1. 打开登录页面\n2. 输入用户名\n3. 输入密码\n4. 点击登录按钮",
            "登录模块",
            "冒烟测试,核心功能"
        ]
        ws.append(example)
        
        # Adjust column widths
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws.column_dimensions[column].width = min(max_length + 2, 50)
        
        # Save to temp file
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, "测试用例导入模板.xlsx")
        wb.save(file_path)
        
        return file_path

    @staticmethod
    def export_testcases(test_cases: List[Dict], project_name: str = "") -> str:
        """
        Export test cases to Excel file.
        
        Args:
            test_cases: List of test case dictionaries with keys:
                - name: 用例名称
                - remark: 用例描述
                - steps: 步骤列表
                - category_name: 分类名称
                - tags: 标签列表
            project_name: 项目名称（用于文件名）
        
        Returns:
            str: Path to the generated Excel file
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "测试用例"
        
        # Headers (same as import template)
        headers = ["用例名称", "用例描述", "测试步骤", "分类", "标签"]
        ws.append(headers)
        
        # Style for header row
        from openpyxl.styles import Font, Alignment
        header_font = Font(bold=True)
        for cell in ws[1]:
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Add test cases
        for case in test_cases:
            # Format steps
            steps = case.get("steps", [])
            if isinstance(steps, list):
                steps_text = "\n".join([
                    f"{i+1}. {step.get('remark', '') or step.get('action', '')}"
                    for i, step in enumerate(steps) if step
                ])
            else:
                steps_text = str(steps) if steps else ""
            
            # Format tags
            tags = case.get("tags", [])
            if isinstance(tags, list):
                tags_text = ", ".join(tags)
            else:
                tags_text = str(tags) if tags else ""
            
            row = [
                case.get("name", ""),
                case.get("remark", ""),
                steps_text,
                case.get("category_name", ""),
                tags_text
            ]
            ws.append(row)
        
        # Adjust column widths
        column_widths = {
            'A': 30,  # 用例名称
            'B': 40,  # 用例描述
            'C': 60,  # 测试步骤
            'D': 15,  # 分类
            'E': 20,  # 标签
        }
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width
        
        # Set row height for better readability
        for row in ws.iter_rows(min_row=2, max_row=len(test_cases) + 1):
            ws.row_dimensions[row[0].row].height = 60
        
        # Enable text wrap for steps column
        from openpyxl.styles import Alignment
        for row in ws.iter_rows(min_row=2, max_row=len(test_cases) + 1, min_col=3, max_col=3):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical='top')
        
        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        project_suffix = f"_{project_name}" if project_name else ""
        filename = f"测试用例导出{project_suffix}_{timestamp}.xlsx"
        
        # Save to temp file
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, filename)
        wb.save(file_path)
        
        return file_path

    @staticmethod
    def export_qt_testcases(test_cases: List[Dict], project_name: str = "") -> str:
        """
        Export Qt test cases to Excel file.
        Similar to export_testcases but handles Qt-specific step format.
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Qt测试用例"
        
        # Headers
        headers = ["用例名称", "用例描述", "测试步骤"]
        ws.append(headers)
        
        # Style for header row
        from openpyxl.styles import Font, Alignment
        header_font = Font(bold=True)
        for cell in ws[1]:
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Add test cases
        for case in test_cases:
            # Format steps
            steps = case.get("steps", [])
            if isinstance(steps, list):
                steps_text = "\n".join([
                    f"{i+1}. {step.get('remark', '') or step.get('action', '')}"
                    for i, step in enumerate(steps) if step
                ])
            else:
                steps_text = str(steps) if steps else ""
            
            row = [
                case.get("name", ""),
                case.get("remark", ""),
                steps_text
            ]
            ws.append(row)
        
        # Adjust column widths
        column_widths = {
            'A': 30,  # 用例名称
            'B': 40,  # 用例描述
            'C': 60,  # 测试步骤
        }
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width
        
        # Set row height
        for row in ws.iter_rows(min_row=2, max_row=len(test_cases) + 1):
            ws.row_dimensions[row[0].row].height = 60
        
        # Enable text wrap
        from openpyxl.styles import Alignment
        for row in ws.iter_rows(min_row=2, max_row=len(test_cases) + 1, min_col=3, max_col=3):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical='top')
        
        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        project_suffix = f"_{project_name}" if project_name else ""
        filename = f"Qt测试用例导出{project_suffix}_{timestamp}.xlsx"
        
        # Save to temp file
        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, filename)
        wb.save(file_path)
        
        return file_path
