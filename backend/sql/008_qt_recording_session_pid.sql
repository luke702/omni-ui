-- Add recorder_pid column to qt_recording_sessions table
ALTER TABLE qt_recording_sessions ADD COLUMN IF NOT EXISTS recorder_pid INTEGER;
