-- 项目级 AI 配置：地址与 API Key（加密存储），供 AI 执行与 AI 断言使用
ALTER TABLE projects ADD COLUMN IF NOT EXISTS openai_base_url VARCHAR(500);
ALTER TABLE projects ADD COLUMN IF NOT EXISTS api_key_encrypted TEXT;
