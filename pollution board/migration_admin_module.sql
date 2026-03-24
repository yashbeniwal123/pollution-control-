-- =====================================================
-- Migration Script: Admin Module
-- Smart Pollution Monitoring & Complaint Management
-- Run this script on your existing database to add
-- the new tables and columns needed for the Admin Module.
-- =====================================================

USE pollution_monitoring;

-- 1. Add 'location' column to Complaint table (if not exists)
ALTER TABLE Complaint ADD COLUMN IF NOT EXISTS location VARCHAR(255) DEFAULT NULL;

-- 2. Add CO and O3 columns to PollutionData table (if not exists)
ALTER TABLE PollutionData ADD COLUMN IF NOT EXISTS CO FLOAT DEFAULT NULL;
ALTER TABLE PollutionData ADD COLUMN IF NOT EXISTS O3 FLOAT DEFAULT NULL;

-- 3. Create Notice table
CREATE TABLE IF NOT EXISTS Notice (
    notice_id INT AUTO_INCREMENT PRIMARY KEY,
    message TEXT NOT NULL,
    issue_date DATE NOT NULL,
    industry_id INT,
    admin_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (industry_id) REFERENCES Industry(industry_id) ON DELETE CASCADE,
    FOREIGN KEY (admin_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

-- 4. Create Report table
CREATE TABLE IF NOT EXISTS Report (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    month INT NOT NULL,
    year INT NOT NULL,
    generated_by INT,
    file_path VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (generated_by) REFERENCES Users(user_id) ON DELETE SET NULL
);
