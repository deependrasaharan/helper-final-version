-- HR Plagiarism Checker Database Schema
-- Run this in your Supabase SQL Editor to set up the database
-- This will DROP existing tables and create fresh ones

-- ============================================
-- DROP EXISTING TABLES
-- ============================================

-- Drop tables if they exist (in correct order for foreign keys)
DROP TABLE IF EXISTS hr_contacts CASCADE;
DROP TABLE IF EXISTS plagiarism_reports CASCADE;
DROP TABLE IF EXISTS analysis_sessions CASCADE;

-- ============================================
-- CREATE TABLES
-- ============================================

-- Main table for storing unique HR contacts
CREATE TABLE hr_contacts (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    
    -- Company information
    company_name VARCHAR(500),
    location VARCHAR(500),
    
    -- HR Contact details
    hr_name VARCHAR(255),
    designation VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    linkedin_url VARCHAR(500),
    
    -- Metadata
    source_file VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Unique constraint to prevent duplicates
    CONSTRAINT unique_email_phone UNIQUE NULLS NOT DISTINCT (email, phone)
);

-- Create indexes for faster queries
CREATE INDEX idx_hr_contacts_email ON hr_contacts(email);
CREATE INDEX idx_hr_contacts_phone ON hr_contacts(phone);
CREATE INDEX idx_hr_contacts_company ON hr_contacts(company_name);
CREATE INDEX idx_hr_contacts_hr_name ON hr_contacts(hr_name);
CREATE INDEX idx_hr_contacts_created_at ON hr_contacts(created_at DESC);

-- Enable Row Level Security (optional - enable if needed)
-- ALTER TABLE hr_contacts ENABLE ROW LEVEL SECURITY;

-- Create a policy to allow all operations for authenticated users (if RLS is enabled)
-- CREATE POLICY "Allow all for authenticated" ON hr_contacts
--     FOR ALL
--     USING (true)
--     WITH CHECK (true);

-- ============================================
-- HELPER FUNCTIONS
-- ============================================

-- Function to update the updated_at timestamp automatically
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger to auto-update updated_at
DROP TRIGGER IF EXISTS update_hr_contacts_updated_at ON hr_contacts;
CREATE TRIGGER update_hr_contacts_updated_at
    BEFORE UPDATE ON hr_contacts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- OPTIONAL: Analytics table for tracking plagiarism reports
-- ============================================

CREATE TABLE analysis_sessions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    session_id VARCHAR(100) UNIQUE,
    files_analyzed INTEGER DEFAULT 0,
    total_records INTEGER DEFAULT 0,
    matches_found INTEGER DEFAULT 0,
    unique_entries_stored INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_analysis_sessions_created ON analysis_sessions(created_at DESC);

-- ============================================
-- SAMPLE QUERIES (for reference)
-- ============================================

-- Get all unique contacts:
-- SELECT * FROM hr_contacts ORDER BY created_at DESC;

-- Get contacts by company:
-- SELECT * FROM hr_contacts WHERE company_name ILIKE '%company_name%';

-- Get duplicate check:
-- SELECT email, phone, COUNT(*) as count 
-- FROM hr_contacts 
-- GROUP BY email, phone 
-- HAVING COUNT(*) > 1;

-- Get total count:
-- SELECT COUNT(*) FROM hr_contacts;

-- ============================================
-- GRANT PERMISSIONS (for Supabase anon key)
-- ============================================

-- These permissions allow the anon key to perform CRUD operations
-- Supabase handles this automatically, but if needed:

-- GRANT SELECT, INSERT, UPDATE, DELETE ON hr_contacts TO anon;
-- GRANT SELECT, INSERT, UPDATE, DELETE ON hr_contacts TO authenticated;
-- GRANT SELECT, INSERT ON analysis_sessions TO anon;
-- GRANT SELECT, INSERT ON analysis_sessions TO authenticated;
