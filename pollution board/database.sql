CREATE DATABASE IF NOT EXISTS pollution_monitoring;
USE pollution_monitoring;

-- Users table: stores Admin, Industry, and Citizen accounts
CREATE TABLE Users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    contact VARCHAR(20),
    role ENUM('Admin', 'Industry', 'Citizen') NOT NULL
);

-- Industry table: stores registered industry details
CREATE TABLE Industry (
    industry_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(255) NOT NULL,
    location VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'Pending',
    user_id INT,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

-- Complaint table: stores citizen complaints
CREATE TABLE Complaint (
    complaint_id INT AUTO_INCREMENT PRIMARY KEY,
    description TEXT NOT NULL,
    location VARCHAR(255),
    image_path VARCHAR(255),
    status VARCHAR(50) DEFAULT 'Pending',
    user_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

-- PollutionData table: stores pollution readings
CREATE TABLE PollutionData (
    data_id INT AUTO_INCREMENT PRIMARY KEY,
    date DATE NOT NULL,
    PM2_5 FLOAT NOT NULL,
    PM10 FLOAT NOT NULL,
    SO2 FLOAT,
    NOx FLOAT,
    CO FLOAT,
    O3 FLOAT,
    AQI FLOAT NOT NULL,
    industry_id INT,
    FOREIGN KEY (industry_id) REFERENCES Industry(industry_id) ON DELETE CASCADE
);

-- Notice table: stores notices issued by admin to industries
CREATE TABLE Notice (
    notice_id INT AUTO_INCREMENT PRIMARY KEY,
    message TEXT NOT NULL,
    issue_date DATE NOT NULL,
    industry_id INT,
    admin_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (industry_id) REFERENCES Industry(industry_id) ON DELETE CASCADE,
    FOREIGN KEY (admin_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

-- Report table: stores generated pollution reports
CREATE TABLE Report (
    report_id INT AUTO_INCREMENT PRIMARY KEY,
    month INT NOT NULL,
    year INT NOT NULL,
    generated_by INT,
    file_path VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (generated_by) REFERENCES Users(user_id) ON DELETE SET NULL
);

-- Insert default admin
INSERT INTO Users (name, email, password, contact, role) 
VALUES ('System Admin', 'admin@example.com', 'admin123', '1234567890', 'Admin');
