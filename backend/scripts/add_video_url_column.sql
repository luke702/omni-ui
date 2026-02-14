-- 为执行记录表增加录屏回放 URL 字段（执行过程录屏功能）
-- PostgreSQL:
ALTER TABLE execution_records ADD COLUMN IF NOT EXISTS video_url VARCHAR(500);
