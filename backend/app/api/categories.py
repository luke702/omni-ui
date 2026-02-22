"""Categories API: CRUD for test case categories."""
import logging
from flask import request
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt

from app.extensions import db
from app.models import Category, TestCase
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid

logger = logging.getLogger(__name__)
ns = Namespace("categories", description="Test case categories")

# API models for documentation
category_model = ns.model("Category", {
    "id": fields.String(description="Category ID"),
    "name": fields.String(description="Category name"),
    "description": fields.String(description="Category description"),
    "parent_id": fields.String(description="Parent category ID"),
    "level": fields.Integer(description="Category level"),
    "sort_order": fields.Integer(description="Sort order"),
    "is_active": fields.Boolean(description="Is active"),
    "testcase_count": fields.Integer(description="Number of test cases"),
})


def _org_id():
    return get_jwt().get("org_id")


def _category_for_org(category_id):
    """Get category and verify it belongs to the organization."""
    if not is_valid_uuid(category_id):
        return None, "Invalid id"
    cat = db.session.get(Category, category_id)
    if not cat or str(cat.org_id) != str(_org_id()):
        return None, "Not found"
    return cat, None


@ns.route("")
class CategoryList(Resource):
    @jwt_required()
    @ns.doc("list_categories")
    def get(self):
        """List all categories for the organization."""
        org = _org_id()
        parent_id = request.args.get("parent_id")
        include_inactive = request.args.get("include_inactive", "false").lower() == "true"
        
        logger.info(f"[分类管理] 查询分类列表: org_id={org}, parent_id={parent_id}, include_inactive={include_inactive}")
        
        query = Category.query.filter_by(org_id=org)
        
        if parent_id:
            if parent_id == "null" or parent_id == "root":
                query = query.filter(Category.parent_id.is_(None))
            elif is_valid_uuid(parent_id):
                query = query.filter_by(parent_id=parent_id)
        
        if not include_inactive:
            query = query.filter_by(is_active=True)
        
        categories = query.order_by(Category.sort_order, Category.name).all()
        logger.debug(f"[分类管理] 查询结果: org_id={org}, count={len(categories)}")
        return api_success([c.to_dict() for c in categories])

    @jwt_required()
    @ns.doc("create_category")
    def post(self):
        """Create a new category."""
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        description = (data.get("description") or "").strip() or None
        parent_id = data.get("parent_id")
        sort_order = data.get("sort_order", 0)
        org = _org_id()
        
        logger.info(f"[分类管理] 创建分类: org_id={org}, name={name}, parent_id={parent_id}")
        
        if not name:
            logger.warning(f"[分类管理] 分类名称为空: org_id={org}")
            return api_error("Category name is required"), 400
        
        # Validate parent_id if provided
        level = 0
        if parent_id:
            if not is_valid_uuid(parent_id):
                logger.warning(f"[分类管理] 父分类ID无效: org_id={org}, parent_id={parent_id}")
                return api_error("Invalid parent_id"), 400
            parent = db.session.get(Category, parent_id)
            if not parent or str(parent.org_id) != str(_org_id()):
                logger.error(f"[分类管理] 父分类不存在: org_id={org}, parent_id={parent_id}")
                return api_error("Parent category not found"), 404
            level = parent.level + 1
            logger.debug(f"[分类管理] 父分类: parent_name={parent.name}, level={level}")
        
        category = Category(
            org_id=_org_id(),
            name=name,
            description=description,
            parent_id=parent_id if parent_id else None,
            level=level,
            sort_order=sort_order
        )
        db.session.add(category)
        db.session.commit()
        
        logger.info(f"[分类管理] 分类已创建: category_id={category.id}, name={name}, level={level}")
        return api_success(category.to_dict()), 201


@ns.route("/tree")
class CategoryTree(Resource):
    @jwt_required()
    @ns.doc("get_category_tree")
    def get(self):
        """Get categories as a tree structure."""
        org = _org_id()
        include_inactive = request.args.get("include_inactive", "false").lower() == "true"
        
        # Get root categories
        query = Category.query.filter_by(org_id=org, parent_id=None)
        if not include_inactive:
            query = query.filter_by(is_active=True)
        
        root_categories = query.order_by(Category.sort_order, Category.name).all()
        return api_success([c.to_dict(include_children=True) for c in root_categories])


@ns.route("/<string:category_id>")
class CategoryDetail(Resource):
    @jwt_required()
    @ns.doc("get_category")
    def get(self, category_id):
        """Get a single category."""
        cat, err = _category_for_org(category_id)
        if err:
            return api_error(err), 404
        return api_success(cat.to_dict(include_children=True))

    @jwt_required()
    @ns.doc("update_category")
    def put(self, category_id):
        """Update a category."""
        cat, err = _category_for_org(category_id)
        if err:
            return api_error(err), 404
        
        data = request.get_json() or {}
        
        if "name" in data:
            name = (data.get("name") or "").strip()
            if not name:
                return api_error("Category name cannot be empty"), 400
            cat.name = name
        
        if "description" in data:
            cat.description = (data.get("description") or "").strip() or None
        
        if "sort_order" in data:
            cat.sort_order = data.get("sort_order", 0)
        
        if "is_active" in data:
            cat.is_active = bool(data.get("is_active"))
        
        db.session.commit()
        return api_success(cat.to_dict())

    @jwt_required()
    @ns.doc("delete_category")
    def delete(self, category_id):
        """Delete a category."""
        cat, err = _category_for_org(category_id)
        if err:
            return api_error(err), 404
        
        # Check for children
        children_count = Category.query.filter_by(parent_id=category_id).count()
        if children_count > 0:
            return api_error(f"Cannot delete category with {children_count} child categories"), 400
        
        # Check for test cases
        testcase_count = TestCase.query.filter_by(category_id=category_id).count()
        if testcase_count > 0:
            return api_error(f"Cannot delete category with {testcase_count} test cases"), 400
        
        db.session.delete(cat)
        db.session.commit()
        return api_success(message="Category deleted")


@ns.route("/<string:category_id>/testcases")
class CategoryTestCases(Resource):
    @jwt_required()
    @ns.doc("get_category_testcases")
    def get(self, category_id):
        """Get test cases in this category."""
        cat, err = _category_for_org(category_id)
        if err:
            return api_error(err), 404
        
        include_children = request.args.get("include_children", "false").lower() == "true"
        
        if include_children:
            # Get all descendant category IDs
            category_ids = _get_descendant_ids(category_id)
            category_ids.append(category_id)
            testcases = TestCase.query.filter(TestCase.category_id.in_(category_ids)).all()
        else:
            testcases = TestCase.query.filter_by(category_id=category_id).all()
        
        return api_success([{
            "id": str(tc.id),
            "name": tc.name,
            "project_id": str(tc.project_id),
            "tags": tc.tags or [],
            "created_at": tc.created_at.isoformat() if tc.created_at else None
        } for tc in testcases])


def _get_descendant_ids(category_id):
    """Recursively get all descendant category IDs."""
    children = Category.query.filter_by(parent_id=category_id).all()
    ids = []
    for child in children:
        ids.append(str(child.id))
        ids.extend(_get_descendant_ids(str(child.id)))
    return ids
