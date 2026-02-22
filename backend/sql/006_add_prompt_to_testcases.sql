-- Migration: Add prompt_config to test cases
-- Adds per-testcase prompt configuration

-- Add prompt_config to test_cases table
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'test_cases' AND column_name = 'prompt_config'
    ) THEN
        ALTER TABLE test_cases ADD COLUMN prompt_config TEXT;
    END IF;
END $$;

-- Add prompt_config to qt_test_cases table
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'qt_test_cases' AND column_name = 'prompt_config'
    ) THEN
        ALTER TABLE qt_test_cases ADD COLUMN prompt_config TEXT;
    END IF;
END $$;
