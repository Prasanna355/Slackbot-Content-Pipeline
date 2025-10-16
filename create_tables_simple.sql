-- Simple Database Migration Script
-- Copy and paste this entire script into Supabase SQL Editor and click "Run"

-- Create search_results table
CREATE TABLE IF NOT EXISTS search_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cluster_id UUID NOT NULL,
    rank INTEGER NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    headings JSONB DEFAULT '{}'::jsonb,
    content_summary TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create outlines table
CREATE TABLE IF NOT EXISTS outlines (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cluster_id UUID NOT NULL,
    structure JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create post_ideas table
CREATE TABLE IF NOT EXISTS post_ideas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cluster_id UUID NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    target_audience TEXT,
    key_points JSONB DEFAULT '[]'::jsonb,
    estimated_word_count INTEGER DEFAULT 1500,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Add indexes
CREATE INDEX IF NOT EXISTS idx_search_results_cluster ON search_results(cluster_id);
CREATE INDEX IF NOT EXISTS idx_outlines_cluster ON outlines(cluster_id);
CREATE INDEX IF NOT EXISTS idx_post_ideas_cluster ON post_ideas(cluster_id);

-- Update clusters table to add completion flags
ALTER TABLE clusters ADD COLUMN IF NOT EXISTS search_completed BOOLEAN DEFAULT FALSE;
ALTER TABLE clusters ADD COLUMN IF NOT EXISTS outline_generated BOOLEAN DEFAULT FALSE;
ALTER TABLE clusters ADD COLUMN IF NOT EXISTS post_idea_generated BOOLEAN DEFAULT FALSE;

-- Verify tables were created
SELECT
    'search_results' AS table_name,
    COUNT(*) AS row_count
FROM search_results
UNION ALL
SELECT 'outlines', COUNT(*) FROM outlines
UNION ALL
SELECT 'post_ideas', COUNT(*) FROM post_ideas;
