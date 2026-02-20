-- Qt UI 自动化独立表（与浏览器表无外键关联）
CREATE TABLE IF NOT EXISTS qt_projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(100) NOT NULL,
    app_path VARCHAR(500) NOT NULL,
    app_args VARCHAR(500),
    working_dir VARCHAR(500),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS qt_test_cases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    qt_project_id UUID NOT NULL REFERENCES qt_projects(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    remark TEXT,
    steps JSONB NOT NULL DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS qt_execution_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    qt_testcase_id UUID NOT NULL REFERENCES qt_test_cases(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    runner_id VARCHAR(100),
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS qt_execution_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    qt_execution_id UUID NOT NULL REFERENCES qt_execution_records(id) ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    level VARCHAR(20) NOT NULL DEFAULT 'INFO',
    message TEXT,
    tool VARCHAR(100),
    detail JSONB,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS qt_screenshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    qt_execution_id UUID NOT NULL REFERENCES qt_execution_records(id) ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS qt_recording_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    qt_project_id UUID NOT NULL REFERENCES qt_projects(id) ON DELETE CASCADE,
    created_by UUID REFERENCES users(id),
    status VARCHAR(32) NOT NULL DEFAULT 'recording',
    steps JSONB NOT NULL DEFAULT '[]',
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    stopped_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_qt_projects_org ON qt_projects(org_id);
CREATE INDEX IF NOT EXISTS idx_qt_test_cases_project ON qt_test_cases(qt_project_id);
CREATE INDEX IF NOT EXISTS idx_qt_execution_records_testcase ON qt_execution_records(qt_testcase_id);
CREATE INDEX IF NOT EXISTS idx_qt_execution_logs_execution ON qt_execution_logs(qt_execution_id);
CREATE INDEX IF NOT EXISTS idx_qt_screenshots_execution ON qt_screenshots(qt_execution_id);
CREATE INDEX IF NOT EXISTS idx_qt_recording_sessions_project ON qt_recording_sessions(qt_project_id);
