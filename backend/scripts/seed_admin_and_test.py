r"""
在应用上下文中创建管理员账号、项目与登录测试用例。
用法: 在 backend 目录执行且已设置 .env 中的 DATABASE_URL（如 localhost:5435）
  python scripts/seed_admin_and_test.py
"""
import os
import sys

# 确保 backend 在 path 中
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

# 加载 .env（先 backend 再项目根）
from dotenv import load_dotenv
load_dotenv(backend_dir)
load_dotenv(os.path.dirname(backend_dir))


def run():
    from app import create_app
    from app.extensions import db
    from app.models import User, Organization, Project, TestCase

    app = create_app()
    with app.app_context():
        # 若 password_hash 为 128 则改为 256（兼容 scrypt 等长哈希）
        try:
            db.session.execute(db.text(
                "ALTER TABLE users ALTER COLUMN password_hash TYPE VARCHAR(256)"
            ))
            db.session.commit()
        except Exception:
            db.session.rollback()
        email = "admin@admin.com"
        password = "Aa123456"
        user = User.query.filter_by(email=email).first()
        if user:
            user.set_password(password)
            db.session.commit()
            print(f"用户已存在，已更新密码: {email}")
        else:
            org = Organization(name="Org-admin")
            db.session.add(org)
            db.session.flush()
            user = User(email=email, name="Admin", org_id=org.id)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            org.owner_id = user.id
            db.session.commit()
            print(f"已注册: {email}")

        # 创建项目：登录目标 192.168.8.90:7788
        base_url = "http://192.168.8.90:7788"
        project = Project.query.filter_by(org_id=user.org_id, url=base_url).first()
        if not project:
            project = Project(
                org_id=user.org_id,
                name="AdminCMS(192.168.8.90:7788)",
                url=base_url,
                login_url=base_url,
                description="示例项目",
            )
            db.session.add(project)
            db.session.commit()
            print(f"已创建项目: {project.name}")
        else:
            project.login_url = base_url
            db.session.commit()
            print(f"已更新项目: {project.name}")

        # 创建测试用例：执行登录
        case_name = "登录 AdminCMS"
        tc = TestCase.query.filter_by(org_id=user.org_id, project_id=project.id, name=case_name).first()
        steps = [
            {"action": "navigate", "selector": None, "value": base_url, "assertion": None, "ai_assertion": None},
            {"action": "login", "selector": None, "value": None, "assertion": None, "ai_assertion": None},
        ]
        if not tc:
            tc = TestCase(
                org_id=user.org_id,
                project_id=project.id,
                name=case_name,
                steps=steps,
                created_by=user.id,
            )
            db.session.add(tc)
            db.session.commit()
            print(f"已创建测试用例: {case_name}")
        else:
            tc.steps = steps
            db.session.commit()
            print(f"已更新测试用例: {case_name}")

        print("完成。请使用 admin@admin.com / Aa123456 登录前端，在测试用例中点击「执行」运行「登录 AdminCMS」。")


def encrypt_password(app, plain: str):
    from cryptography.fernet import Fernet
    key = app.config.get("ENCRYPTION_KEY", "")
    if isinstance(key, str):
        key = key.encode()
    try:
        f = Fernet(key)
    except Exception:
        # 无效密钥时使用与 .env 中一致的默认密钥
        key = b"rgi7Uwv_Mf2dVdDSd0YKLfsylK3tYR0lIJDSJAK6J-I="
        f = Fernet(key)
    return f.encrypt(plain.encode()).decode()


if __name__ == "__main__":
    run()
