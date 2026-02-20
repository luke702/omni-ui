-- 用例表增加备注字段
ALTER TABLE test_cases ADD COLUMN IF NOT EXISTS remark TEXT;
