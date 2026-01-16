-- College Information Database Schema
-- Used to answer college-related questions from HRs
-- Run this in your Supabase SQL Editor

-- ============================================
-- DROP EXISTING TABLE IF EXISTS
-- ============================================
DROP TABLE IF EXISTS colleges CASCADE;

-- ============================================
-- CREATE COLLEGES TABLE
-- ============================================
CREATE TABLE colleges (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    
    -- Basic Information
    college_name VARCHAR(500) NOT NULL,
    short_name VARCHAR(50),  -- e.g., CCET, PEC, TIET
    location VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(100),
    
    -- Affiliation & Accreditation
    affiliation VARCHAR(255),  -- e.g., Panjab University, PTU
    accreditation TEXT,  -- e.g., AICTE approved, NAAC A+, NBA accredited
    established_year INTEGER,
    college_type VARCHAR(50),  -- Government, Private, Autonomous
    
    -- Placement Metrics
    average_package DECIMAL(10, 2),  -- in LPA
    median_package DECIMAL(10, 2),   -- in LPA
    highest_package DECIMAL(10, 2),  -- in LPA
    expected_package DECIMAL(10, 2), -- minimum expected/asked by students in LPA
    minimum_stipend INTEGER,         -- in thousands (₹)
    placement_percentage DECIMAL(5, 2),  -- e.g., 85.50
    
    -- Academic Information
    available_branches TEXT[],  -- Array of branches like CSE, ECE, etc.
    total_intake INTEGER,       -- Total student intake per year
    
    -- Contact Information
    tpo_email VARCHAR(255),
    tpo_name VARCHAR(255),
    tpo_phone VARCHAR(50),
    college_website VARCHAR(255),
    
    -- Selling Points / USPs (stored as JSON for flexibility)
    selling_points JSONB,
    
    -- Additional Info
    notable_recruiters TEXT[],  -- Array of company names
    infrastructure_highlights TEXT,
    remarks TEXT,
    
    -- Metadata
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for faster queries
CREATE INDEX idx_colleges_name ON colleges(college_name);
CREATE INDEX idx_colleges_short_name ON colleges(short_name);
CREATE INDEX idx_colleges_city ON colleges(city);
CREATE INDEX idx_colleges_average_package ON colleges(average_package DESC);

-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_colleges_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_colleges_timestamp
    BEFORE UPDATE ON colleges
    FOR EACH ROW
    EXECUTE FUNCTION update_colleges_updated_at();

-- ============================================
-- INSERT SAMPLE DATA - CCET
-- ============================================
INSERT INTO colleges (
    college_name,
    short_name,
    location,
    city,
    state,
    affiliation,
    accreditation,
    established_year,
    college_type,
    average_package,
    median_package,
    highest_package,
    expected_package,
    minimum_stipend,
    placement_percentage,
    available_branches,
    total_intake,
    tpo_email,
    tpo_name,
    college_website,
    selling_points,
    notable_recruiters,
    infrastructure_highlights,
    remarks
) VALUES (
    'Chandigarh College of Engineering and Technology',
    'CCET',
    'Sector 26, Chandigarh',
    'Chandigarh',
    'Chandigarh (UT)',
    'Panjab University',
    'AICTE approved, NBA accredited',
    1973,
    'Government',
    6.12,
    6.00,
    10.00,
    4.00,
    10,
    85.00,
    ARRAY['Computer Science Engineering (CSE)', 'Electronics & Communication Engineering (ECE)', 'Mechanical Engineering', 'Civil Engineering'],
    480,
    'tpo@ccet.ac.in',
    'Training & Placement Officer',
    'https://ccet.ac.in',
    '{
        "student_development": [
            "Pre-placement training programs",
            "Mock interview sessions",
            "Resume building workshops",
            "Soft skills development"
        ],
        "learning_resources": [
            "NPTEL course access",
            "MIT OpenCourseWare access",
            "Online certification support",
            "Technical workshops"
        ],
        "industry_connect": [
            "Alumni week programs",
            "Industry expert lectures",
            "Corporate mentorship",
            "Internship assistance"
        ],
        "facilities": [
            "Modern computer labs",
            "Well-equipped libraries",
            "Sports facilities",
            "Hostel accommodation"
        ],
        "achievements": [
            "Consistently high placement records",
            "Strong alumni network",
            "Research publications",
            "Hackathon winners"
        ]
    }'::jsonb,
    ARRAY['Infosys', 'TCS', 'Wipro', 'HCL', 'Cognizant', 'Tech Mahindra', 'Capgemini', 'Accenture'],
    'State-of-the-art labs, Central library with 50,000+ books, Wi-Fi enabled campus, Auditorium, Sports complex',
    'One of the premier government engineering colleges in the region with strong industry connections.'
);

-- ============================================
-- USEFUL QUERIES
-- ============================================

-- Get all colleges with placement info
-- SELECT college_name, short_name, average_package, highest_package, placement_percentage FROM colleges ORDER BY average_package DESC;

-- Get colleges in a city
-- SELECT * FROM colleges WHERE city = 'Chandigarh';

-- Get colleges with average package > 6 LPA
-- SELECT college_name, average_package, available_branches FROM colleges WHERE average_package > 6;

-- Get selling points for a college
-- SELECT college_name, selling_points FROM colleges WHERE short_name = 'CCET';

-- Search colleges by branch
-- SELECT college_name, available_branches FROM colleges WHERE 'CSE' = ANY(available_branches);
