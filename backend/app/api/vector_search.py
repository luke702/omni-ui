"""Vector similarity search for steps."""
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt
from sqlalchemy import text

from app.extensions import db
from app.models import StepVector, TestCase
from app.services.embedding import embed
from app.utils.response import api_success, api_error
from app.utils.validators import is_valid_uuid

ns = Namespace("vector", description="Step vector search")


def _org_id():
    return get_jwt().get("org_id")


@ns.route("/similar-steps")
class SimilarSteps(Resource):
    @jwt_required()
    def post(self):
        """Input: { text, top_k, project_id? }. Return similar steps with case name, step index."""
        data = request.get_json() or {}
        text_query = (data.get("text") or "").strip()
        top_k = min(50, max(1, int(data.get("top_k", 10))))
        project_id = data.get("project_id")
        if not text_query:
            return api_error("text required"), 400
        org = _org_id()
        vec = embed(text_query)
        vec_str = "[" + ",".join(str(x) for x in vec) + "]"
        # pgvector cosine distance: 1 - cosine_similarity, order by embedding <=> vec
        sql = """
            SELECT sv.id, sv.testcase_id, sv.step_index, sv.step_text,
                   1 - (sv.embedding <=> :vec::vector) AS similarity
            FROM step_vectors sv
            WHERE sv.org_id = :org_id
            ORDER BY sv.embedding <=> :vec::vector
            LIMIT :limit
        """
        params = {"vec": vec_str, "org_id": str(org), "limit": top_k}
        if project_id and is_valid_uuid(project_id):
            sql = """
                SELECT sv.id, sv.testcase_id, sv.step_index, sv.step_text,
                       1 - (sv.embedding <=> :vec::vector) AS similarity
                FROM step_vectors sv
                JOIN test_cases tc ON tc.id = sv.testcase_id AND tc.project_id = :project_id
                WHERE sv.org_id = :org_id
                ORDER BY sv.embedding <=> :vec::vector
                LIMIT :limit
            """
            params["project_id"] = str(project_id)
        rows = db.session.execute(text(sql), params).fetchall()
        case_ids = list({str(r.testcase_id) for r in rows})
        cases = {str(c.id): c.name for c in TestCase.query.filter(TestCase.id.in_(case_ids)).all()}
        return api_success({
            "items": [{
                "testcase_id": str(r.testcase_id),
                "testcase_name": cases.get(str(r.testcase_id), ""),
                "step_index": r.step_index,
                "step_text": r.step_text,
                "similarity": float(r.similarity) if r.similarity is not None else 0,
            } for r in rows],
        })
