-- =====================================================================
-- AI-Powered Fake Job Detection Platform
-- Database Schema (matches Chapter Four ERD - Figure 4.8)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS fake_job_detection
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE fake_job_detection;

-- ---------------------------------------------------------------------
-- USER
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user (
    user_id     INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(150) NOT NULL,
    email       VARCHAR(150) NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,          -- stores a hashed password
    role        ENUM('job_seeker', 'admin') NOT NULL DEFAULT 'job_seeker',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------
-- USER_ACTIVITY
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_activity (
    activity_id     INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    action          VARCHAR(150) NOT NULL,
    activity_time   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    details         TEXT,
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- JOB_CATEGORY
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS job_category (
    category_id     INT AUTO_INCREMENT PRIMARY KEY,
    category_name   VARCHAR(100) NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- JOB_ADVERTISEMENT
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS job_advertisement (
    job_id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    category_id     INT,
    title           VARCHAR(255) NOT NULL,
    company         VARCHAR(255),
    description     TEXT NOT NULL,
    requirements    TEXT,
    benefits        TEXT,
    employment_type VARCHAR(50),
    date_submitted  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status          ENUM('pending', 'analyzed') NOT NULL DEFAULT 'pending',
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES job_category(category_id) ON DELETE SET NULL
);

-- ---------------------------------------------------------------------
-- FRAUD_ANALYSIS
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fraud_analysis (
    analysis_id     INT AUTO_INCREMENT PRIMARY KEY,
    job_id          INT NOT NULL,
    fraud_score     FLOAT NOT NULL,             -- 0.0 - 1.0 probability of being fraudulent
    risk_level      ENUM('Low', 'Medium', 'High') NOT NULL,
    analysis_date   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    model_version   VARCHAR(50) NOT NULL,
    FOREIGN KEY (job_id) REFERENCES job_advertisement(job_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- ANALYSIS_REPORT
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analysis_report (
    report_id       INT AUTO_INCREMENT PRIMARY KEY,
    analysis_id     INT NOT NULL,
    summary         TEXT NOT NULL,
    recommendation  TEXT NOT NULL,
    generated_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (analysis_id) REFERENCES fraud_analysis(analysis_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- FEEDBACK
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id     INT AUTO_INCREMENT PRIMARY KEY,
    report_id       INT NOT NULL,
    user_id         INT NOT NULL,
    feedback_text   TEXT,
    rating          TINYINT CHECK (rating BETWEEN 1 AND 5),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (report_id) REFERENCES analysis_report(report_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- NOTIFICATION
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notification (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    message         VARCHAR(500) NOT NULL,
    is_read         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(user_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------
-- Seed default job categories
-- ---------------------------------------------------------------------
INSERT INTO job_category (category_name) VALUES
    ('Information Technology'),
    ('Sales & Marketing'),
    ('Customer Service'),
    ('Engineering'),
    ('Healthcare'),
    ('Administration'),
    ('Finance'),
    ('Other')
ON DUPLICATE KEY UPDATE category_name = category_name;

-- ---------------------------------------------------------------------
-- Seed a default admin account
-- Default password is 'Admin@123' -- CHANGE THIS after first login.
-- The password hash below is generated with werkzeug's generate_password_hash.
-- (Run scripts/create_admin.py to generate a fresh one if preferred.)
-- ---------------------------------------------------------------------
