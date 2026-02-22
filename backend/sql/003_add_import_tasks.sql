-- Migration: Add import_tasks table
-- Creates import_tasks table for Excel import progress tracking

CREATE TABLE IF NOT EXISTS import_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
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

-- Index for faster lookups
CREATE INDEX IF NOT EXISTS idx_import_tasks_org_id ON import_tasks(org_id);
CREATE INDEX IF NOT EXISTS idx_import_tasks_status ON import_tasks(status);
