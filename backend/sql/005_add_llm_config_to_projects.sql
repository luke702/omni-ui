-- Migration: Add llm_config_id to projects and qt_projects
-- Links projects to LLM configurations

-- Add llm_config_id to projects table
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'projects' AND column_name = 'llm_config_id'
    ) THEN
        ALTER TABLE projects ADD COLUMN llm_config_id UUID REFERENCES llm_configs(id) ON DELETE SET NULL;
    END IF;
END $$;

-- Add llm_config_id to qt_projects table
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'qt_projects' AND column_name = 'llm_config_id'
    ) THEN
        ALTER TABLE qt_projects ADD COLUMN llm_config_id UUID REFERENCES llm_configs(id) ON DELETE SET NULL;
    END IF;
END $$;

-- Create indexes for faster lookups
CREATE INDEX IF NOT EXISTS idx_projects_llm_config_id ON projects(llm_config_id);
CREATE INDEX IF NOT EXISTS idx_qt_projects_llm_config_id ON qt_projects(llm_config_id);
