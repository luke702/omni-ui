-- 执行记录：执行模式 traditional | ai
ALTER TABLE execution_records ADD COLUMN IF NOT EXISTS execution_mode VARCHAR(20) DEFAULT 'traditional';
