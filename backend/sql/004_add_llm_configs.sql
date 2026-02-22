-- Migration: Add LLM configuration tables
-- Creates llm_configs and prompt_configs tables

-- LLM Provider configurations
CREATE TABLE IF NOT EXISTS llm_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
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

-- Prompt template configurations
CREATE TABLE IF NOT EXISTS prompt_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    prompt_type VARCHAR(50),
    content TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_llm_configs_org_id ON llm_configs(org_id);
CREATE INDEX IF NOT EXISTS idx_llm_configs_is_default ON llm_configs(org_id, is_default);
CREATE INDEX IF NOT EXISTS idx_prompt_configs_org_id ON prompt_configs(org_id);
CREATE INDEX IF NOT EXISTS idx_prompt_configs_type ON prompt_configs(prompt_type);
