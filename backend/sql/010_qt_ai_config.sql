-- Qt项目AI配置字段
-- 用于存储AI执行所需的配置信息

ALTER TABLE qt_projects ADD COLUMN IF NOT EXISTS openai_base_url VARCHAR(500);
ALTER TABLE qt_projects ADD COLUMN IF NOT EXISTS api_key TEXT;
ALTER TABLE qt_projects ADD COLUMN IF NOT EXISTS api_key_configured BOOLEAN DEFAULT FALSE;

-- Qt执行记录增加执行模式字段
ALTER TABLE qt_execution_records ADD COLUMN IF NOT EXISTS execution_mode VARCHAR(20) DEFAULT 'traditional';

-- Qt批量执行记录增加执行模式字段
ALTER TABLE qt_batch_runs ADD COLUMN IF NOT EXISTS execution_mode VARCHAR(20) DEFAULT 'traditional';

COMMENT ON COLUMN qt_projects.openai_base_url IS 'AI API地址，如 https://api.deepseek.com/v1';
COMMENT ON COLUMN qt_projects.api_key IS 'AI API Key（加密存储）';
COMMENT ON COLUMN qt_projects.api_key_configured IS '标识API Key是否已配置';
COMMENT ON COLUMN qt_execution_records.execution_mode IS '执行模式：traditional=传统执行，ai=AI执行';
COMMENT ON COLUMN qt_batch_runs.execution_mode IS '执行模式：traditional=传统执行，ai=AI执行';
