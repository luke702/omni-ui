-- 执行记录表：录屏回放 URL（执行过程录屏功能）
ALTER TABLE execution_records ADD COLUMN IF NOT EXISTS video_url VARCHAR(500);
