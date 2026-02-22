-- OmniUI 自动化测试平台数据库初始化脚本
-- 包含所有表结构定义，用于全新部署

-- ============================================
-- 扩展
-- ============================================
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================
-- 基础表：组织、用户
-- ============================================

-- 组织表（多租户）
CREATE TABLE IF NOT EXISTS organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    owner_id UUID,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(256) NOT NULL,
    name VARCHAR(50),
    org_id UUID NOT NULL REFERENCES organizations(id),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 分类管理
-- ============================================

-- 分类表
CREATE TABLE IF NOT EXISTS categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(100) NOT NULL,
    description TEXT,
    parent_id UUID REFERENCES categories(id),
    level INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- ============================================
-- LLM 配置管理
-- ============================================

-- LLM Provider 配置表
CREATE TABLE IF NOT EXISTS llm_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    provider_id VARCHAR(50) NOT NULL,
    provider_name VARCHAR(100),
    model_type VARCHAR(50),
    base_url VARCHAR(500),
    model VARCHAR(100),
    api_keys_encrypted JSONB,
    temperature FLOAT DEFAULT 0.7,
    max_tokens INTEGER DEFAULT 4096,
    rate_limit INTEGER DEFAULT 2,
    is_active BOOLEAN DEFAULT TRUE,
    is_default BOOLEAN DEFAULT FALSE,
    current_key_index INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- 提示词模板配置表
CREATE TABLE IF NOT EXISTS prompt_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(100) NOT NULL,
    prompt_type VARCHAR(50),
    content TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- ============================================
-- 导入任务管理
-- ============================================

-- 导入任务表（Excel 导入进度追踪）
CREATE TABLE IF NOT EXISTS import_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(255) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    import_mode VARCHAR(20) DEFAULT 'smart',
    status VARCHAR(50) DEFAULT 'pending',
    total_rows INTEGER DEFAULT 0,
    processed_rows INTEGER DEFAULT 0,
    success_rows INTEGER DEFAULT 0,
    failed_rows INTEGER DEFAULT 0,
    current_batch INTEGER DEFAULT 0,
    total_batches INTEGER DEFAULT 0,
    progress_percentage FLOAT DEFAULT 0.0,
    import_options JSONB,
    error_log JSONB,
    result_summary JSONB,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- ============================================
-- Web 自动化表
-- ============================================

-- 项目表
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(100) NOT NULL,
    url VARCHAR(500) NOT NULL,
    login_url VARCHAR(500),
    description TEXT,
    openai_base_url VARCHAR(500),
    api_key_encrypted TEXT,
    llm_config_id UUID REFERENCES llm_configs(id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 测试用例表
CREATE TABLE IF NOT EXISTS test_cases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    project_id UUID NOT NULL REFERENCES projects(id),
    name VARCHAR(200) NOT NULL,
    remark TEXT,
    steps JSON NOT NULL,
    category_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    tags JSONB DEFAULT '[]'::jsonb,
    prompt_config TEXT,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- 执行记录表
CREATE TABLE IF NOT EXISTS execution_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    testcase_id UUID NOT NULL REFERENCES test_cases(id),
    status VARCHAR(20) DEFAULT 'pending',
    execution_mode VARCHAR(20) DEFAULT 'traditional',
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    screenshots JSONB,
    video_url VARCHAR(500),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 执行日志表
CREATE TABLE IF NOT EXISTS execution_logs (
    id BIGSERIAL PRIMARY KEY,
    execution_id UUID NOT NULL REFERENCES execution_records(id),
    seq INTEGER NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    level VARCHAR(10) NOT NULL,
    message TEXT,
    tool VARCHAR(50),
    detail JSONB
);

-- 批量执行记录表
CREATE TABLE IF NOT EXISTS batch_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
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

-- 批量执行项表
CREATE TABLE IF NOT EXISTS batch_run_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_run_id UUID NOT NULL REFERENCES batch_runs(id),
    testcase_id UUID REFERENCES test_cases(id),
    testcase_name VARCHAR(200) NOT NULL DEFAULT '',
    execution_id UUID,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 录制会话表
CREATE TABLE IF NOT EXISTS recording_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    project_id UUID NOT NULL REFERENCES projects(id),
    created_by UUID REFERENCES users(id),
    status VARCHAR(32) NOT NULL DEFAULT 'recording',
    steps JSON NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    stopped_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- 步骤向量表（用于相似度搜索）
CREATE TABLE IF NOT EXISTS step_vectors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    testcase_id UUID NOT NULL REFERENCES test_cases(id),
    step_index INTEGER NOT NULL,
    step_text VARCHAR(500) NOT NULL,
    embedding VECTOR(384),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- Qt 自动化表
-- ============================================

-- Qt项目表
CREATE TABLE IF NOT EXISTS qt_projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(100) NOT NULL,
    app_path VARCHAR(500) NOT NULL,
    app_args VARCHAR(500),
    working_dir VARCHAR(500),
    description TEXT,
    openai_base_url VARCHAR(500),
    api_key TEXT,
    api_key_configured BOOLEAN DEFAULT FALSE,
    llm_config_id UUID REFERENCES llm_configs(id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Qt测试用例表
CREATE TABLE IF NOT EXISTS qt_test_cases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    qt_project_id UUID NOT NULL REFERENCES qt_projects(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    remark TEXT,
    steps JSON NOT NULL,
    prompt_config TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- Qt执行记录表
CREATE TABLE IF NOT EXISTS qt_execution_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    qt_testcase_id UUID NOT NULL REFERENCES qt_test_cases(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    runner_id VARCHAR(100),
    execution_mode VARCHAR(20) DEFAULT 'traditional',
    fast_mode BOOLEAN DEFAULT FALSE,
    step_delay FLOAT DEFAULT 1.0,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    error_message TEXT,
    video_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Qt执行日志表
CREATE TABLE IF NOT EXISTS qt_execution_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    qt_execution_id UUID NOT NULL REFERENCES qt_execution_records(id) ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    level VARCHAR(20) NOT NULL DEFAULT 'INFO',
    message TEXT,
    tool VARCHAR(100),
    detail JSON,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Qt截图表
CREATE TABLE IF NOT EXISTS qt_screenshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    qt_execution_id UUID NOT NULL REFERENCES qt_execution_records(id) ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Qt录制会话表
CREATE TABLE IF NOT EXISTS qt_recording_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    qt_project_id UUID NOT NULL REFERENCES qt_projects(id) ON DELETE CASCADE,
    created_by UUID REFERENCES users(id),
    status VARCHAR(32) NOT NULL DEFAULT 'recording',
    steps JSON NOT NULL,
    recorder_pid INTEGER,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    stopped_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- Qt批量执行记录表
CREATE TABLE IF NOT EXISTS qt_batch_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    qt_project_id UUID NOT NULL REFERENCES qt_projects(id),
    project_name VARCHAR(200) NOT NULL DEFAULT '',
    strategy VARCHAR(20) NOT NULL DEFAULT 'stop',
    execution_mode VARCHAR(20) DEFAULT 'traditional',
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP,
    total_count INTEGER DEFAULT 0,
    passed_count INTEGER DEFAULT 0,
    failed_count INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'running',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Qt批量执行项表
CREATE TABLE IF NOT EXISTS qt_batch_run_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_run_id UUID NOT NULL REFERENCES qt_batch_runs(id) ON DELETE CASCADE,
    qt_testcase_id UUID REFERENCES qt_test_cases(id),
    testcase_name VARCHAR(200) NOT NULL DEFAULT '',
    execution_id UUID,
    status VARCHAR(20) DEFAULT 'pending',
    error_message TEXT,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 迁移追踪表
-- ============================================

-- 迁移脚本执行记录表
CREATE TABLE IF NOT EXISTS schema_migrations (
    script_name VARCHAR(255) NOT NULL PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- 索引
-- ============================================

-- 基础表索引
CREATE INDEX IF NOT EXISTS idx_users_org ON users(org_id);

-- 分类表索引
CREATE INDEX IF NOT EXISTS idx_categories_org_id ON categories(org_id);
CREATE INDEX IF NOT EXISTS idx_categories_parent_id ON categories(parent_id);

-- LLM 配置索引
CREATE INDEX IF NOT EXISTS idx_llm_configs_org_id ON llm_configs(org_id);
CREATE INDEX IF NOT EXISTS idx_llm_configs_is_default ON llm_configs(org_id, is_default);
CREATE INDEX IF NOT EXISTS idx_prompt_configs_org_id ON prompt_configs(org_id);
CREATE INDEX IF NOT EXISTS idx_prompt_configs_type ON prompt_configs(prompt_type);

-- 导入任务索引
CREATE INDEX IF NOT EXISTS idx_import_tasks_org_id ON import_tasks(org_id);
CREATE INDEX IF NOT EXISTS idx_import_tasks_status ON import_tasks(status);

-- Web 表索引
CREATE INDEX IF NOT EXISTS idx_projects_org ON projects(org_id);
CREATE INDEX IF NOT EXISTS idx_projects_llm_config_id ON projects(llm_config_id);
CREATE INDEX IF NOT EXISTS idx_test_cases_project ON test_cases(project_id);
CREATE INDEX IF NOT EXISTS idx_test_cases_category_id ON test_cases(category_id);
CREATE INDEX IF NOT EXISTS idx_test_cases_tags ON test_cases USING GIN (tags);
CREATE INDEX IF NOT EXISTS idx_execution_records_testcase ON execution_records(testcase_id);
CREATE INDEX IF NOT EXISTS idx_execution_logs_execution ON execution_logs(execution_id);
CREATE INDEX IF NOT EXISTS idx_batch_runs_org_project ON batch_runs(org_id, project_id);
CREATE INDEX IF NOT EXISTS idx_batch_run_items_batch_run_id ON batch_run_items(batch_run_id);
CREATE INDEX IF NOT EXISTS idx_recording_sessions_project ON recording_sessions(project_id);
CREATE INDEX IF NOT EXISTS idx_step_vectors_testcase ON step_vectors(testcase_id);

-- Qt 表索引
CREATE INDEX IF NOT EXISTS idx_qt_projects_org ON qt_projects(org_id);
CREATE INDEX IF NOT EXISTS idx_qt_projects_llm_config_id ON qt_projects(llm_config_id);
CREATE INDEX IF NOT EXISTS idx_qt_test_cases_project ON qt_test_cases(qt_project_id);
CREATE INDEX IF NOT EXISTS idx_qt_execution_records_testcase ON qt_execution_records(qt_testcase_id);
CREATE INDEX IF NOT EXISTS idx_qt_execution_logs_execution ON qt_execution_logs(qt_execution_id);
CREATE INDEX IF NOT EXISTS idx_qt_screenshots_execution ON qt_screenshots(qt_execution_id);
CREATE INDEX IF NOT EXISTS idx_qt_recording_sessions_project ON qt_recording_sessions(qt_project_id);
CREATE INDEX IF NOT EXISTS idx_qt_batch_runs_org_id ON qt_batch_runs(org_id);
CREATE INDEX IF NOT EXISTS idx_qt_batch_runs_project_id ON qt_batch_runs(qt_project_id);
CREATE INDEX IF NOT EXISTS idx_qt_batch_runs_status ON qt_batch_runs(status);
CREATE INDEX IF NOT EXISTS idx_qt_batch_run_items_batch_run_id ON qt_batch_run_items(batch_run_id);

-- ============================================
-- 注释
-- ============================================

COMMENT ON COLUMN projects.openai_base_url IS 'AI API地址，如 https://api.deepseek.com/v1';
COMMENT ON COLUMN projects.api_key_encrypted IS 'AI API Key（加密存储）';
COMMENT ON COLUMN projects.llm_config_id IS '关联的 LLM 配置 ID';

COMMENT ON COLUMN test_cases.category_id IS '用例分类 ID';
COMMENT ON COLUMN test_cases.tags IS '用例标签（JSON 数组）';
COMMENT ON COLUMN test_cases.prompt_config IS '用例级别的提示词配置';

COMMENT ON COLUMN execution_records.execution_mode IS '执行模式：traditional=传统执行，ai=AI执行';
COMMENT ON COLUMN execution_records.video_url IS '执行过程录屏回放 URL';

COMMENT ON COLUMN batch_runs.execution_mode IS '执行模式：traditional=传统执行，ai=AI执行';

COMMENT ON COLUMN qt_projects.openai_base_url IS 'AI API地址，如 https://api.deepseek.com/v1';
COMMENT ON COLUMN qt_projects.api_key IS 'AI API Key（加密存储）';
COMMENT ON COLUMN qt_projects.api_key_configured IS '标识API Key是否已配置';
COMMENT ON COLUMN qt_projects.llm_config_id IS '关联的 LLM 配置 ID';

COMMENT ON COLUMN qt_test_cases.prompt_config IS '用例级别的提示词配置';

COMMENT ON COLUMN qt_execution_records.execution_mode IS '执行模式：traditional=传统执行，ai=AI执行';
COMMENT ON COLUMN qt_execution_records.fast_mode IS '快速执行模式，跳过录制间隔';
COMMENT ON COLUMN qt_execution_records.step_delay IS '步骤间隔时间（秒）';
COMMENT ON COLUMN qt_execution_records.video_url IS '执行过程录像URL';

COMMENT ON COLUMN qt_batch_runs.execution_mode IS '执行模式：traditional=传统执行，ai=AI执行';

COMMENT ON COLUMN qt_recording_sessions.recorder_pid IS '录制器进程PID，用于停止时关闭';
