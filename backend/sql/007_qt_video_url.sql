-- Add video_url column to qt_execution_records table
ALTER TABLE qt_execution_records ADD COLUMN IF NOT EXISTS video_url VARCHAR(500);
