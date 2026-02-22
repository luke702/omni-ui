-- Migration: Add categories and testcase fields
-- Creates categories table and adds category_id, tags to test_cases

-- 1. Create categories table
CREATE TABLE IF NOT EXISTS categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    parent_id UUID REFERENCES categories(id) ON DELETE SET NULL,
    level INTEGER DEFAULT 0,
    sort_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

-- Index for faster lookups
CREATE INDEX IF NOT EXISTS idx_categories_org_id ON categories(org_id);
CREATE INDEX IF NOT EXISTS idx_categories_parent_id ON categories(parent_id);

-- 2. Add category_id and tags columns to test_cases (if not exist)
DO $$
BEGIN
    -- Add category_id column if not exists
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'test_cases' AND column_name = 'category_id'
    ) THEN
        ALTER TABLE test_cases ADD COLUMN category_id UUID REFERENCES categories(id) ON DELETE SET NULL;
    END IF;
    
    -- Add tags column if not exists
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'test_cases' AND column_name = 'tags'
    ) THEN
        ALTER TABLE test_cases ADD COLUMN tags JSONB DEFAULT '[]'::jsonb;
    END IF;
END $$;

-- Create index for category_id
CREATE INDEX IF NOT EXISTS idx_test_cases_category_id ON test_cases(category_id);

-- Create GIN index for tags (for efficient array contains queries)
CREATE INDEX IF NOT EXISTS idx_test_cases_tags ON test_cases USING GIN (tags);
