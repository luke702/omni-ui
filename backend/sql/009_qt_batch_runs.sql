-- Qt批量执行表
-- 用于记录Qt用例的批量执行记录

CREATE TABLE IF NOT EXISTS qt_batch_runs (
    id CHAR(36) PRIMARY KEY,
    org_id CHAR(36) NOT NULL,
    qt_project_id CHAR(36) NOT NULL,
    project_name VARCHAR(200) NOT NULL DEFAULT '',
    strategy VARCHAR(20) NOT NULL DEFAULT 'stop',
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    total_count INTEGER DEFAULT 0,
    passed_count INTEGER DEFAULT 0,
    failed_count INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'running',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (org_id) REFERENCES organizations(id),
    FOREIGN KEY (qt_project_id) REFERENCES qt_projects(id)
);

CREATE TABLE IF NOT EXISTS qt_batch_run_items (
    id CHAR(36) PRIMARY KEY,
    batch_run_id CHAR(36) NOT NULL,
    qt_testcase_id CHAR(36),
    testcase_name VARCHAR(200) NOT NULL DEFAULT '',
    execution_id CHAR(36),
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_run_id) REFERENCES qt_batch_runs(id) ON DELETE CASCADE,
    FOREIGN KEY (qt_testcase_id) REFERENCES qt_test_cases(id),
    FOREIGN KEY (execution_id) REFERENCES qt_execution_records(id)
);

CREATE INDEX IF NOT EXISTS idx_qt_batch_runs_org_id ON qt_batch_runs(org_id);
CREATE INDEX IF NOT EXISTS idx_qt_batch_runs_project_id ON qt_batch_runs(qt_project_id);
CREATE INDEX IF NOT EXISTS idx_qt_batch_runs_status ON qt_batch_runs(status);
CREATE INDEX IF NOT EXISTS idx_qt_batch_run_items_batch_run_id ON qt_batch_run_items(batch_run_id);
