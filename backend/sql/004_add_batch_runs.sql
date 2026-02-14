-- 全部执行记录表
CREATE TABLE IF NOT EXISTS batch_runs (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL REFERENCES organizations(id),
    project_id UUID NOT NULL REFERENCES projects(id),
    project_name VARCHAR(200) NOT NULL DEFAULT '',
    strategy VARCHAR(20) NOT NULL DEFAULT 'stop',
    execution_mode VARCHAR(20) NOT NULL DEFAULT 'traditional',
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    total_count INTEGER DEFAULT 0,
    passed_count INTEGER DEFAULT 0,
    failed_count INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'running',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS batch_run_items (
    id UUID PRIMARY KEY,
    batch_run_id UUID NOT NULL REFERENCES batch_runs(id) ON DELETE CASCADE,
    testcase_id UUID REFERENCES test_cases(id),
    testcase_name VARCHAR(200) NOT NULL DEFAULT '',
    execution_id UUID,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_batch_runs_org_project ON batch_runs(org_id, project_id);
CREATE INDEX IF NOT EXISTS idx_batch_run_items_batch_run_id ON batch_run_items(batch_run_id);
