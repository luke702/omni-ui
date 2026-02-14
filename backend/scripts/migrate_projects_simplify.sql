-- 项目管理简化：只保留 项目名称、项目地址、登录地址、描述
-- 增加 description，删除 username/password/selectors/updated_at

ALTER TABLE projects ADD COLUMN IF NOT EXISTS description TEXT;

ALTER TABLE projects DROP COLUMN IF EXISTS username;
ALTER TABLE projects DROP COLUMN IF EXISTS password_encrypted;
ALTER TABLE projects DROP COLUMN IF EXISTS username_selector;
ALTER TABLE projects DROP COLUMN IF EXISTS password_selector;
ALTER TABLE projects DROP COLUMN IF EXISTS submit_selector;
ALTER TABLE projects DROP COLUMN IF EXISTS updated_at;
