-- Library Management System - MySQL 8.0.16+ schema (CHECK constraints are enforced from 8.0.16).
-- Run manually:  mysql -u root -p < schema.sql      (or use: python setup_db.py)

CREATE DATABASE IF NOT EXISTS library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE library_db;

-- Staff accounts. Only salted PBKDF2 hashes are stored, never plaintext passwords.
CREATE TABLE IF NOT EXISTS admins (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Catalog. `available` = copies currently on the shelf (quantity minus active loans).
CREATE TABLE IF NOT EXISTS books (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    title     VARCHAR(200) NOT NULL,
    author    VARCHAR(150) NOT NULL,
    category  VARCHAR(80)  NOT NULL,
    quantity  INT NOT NULL DEFAULT 1,
    available INT NOT NULL DEFAULT 1,
    CONSTRAINT chk_books_stock CHECK (quantity >= 0 AND available >= 0 AND available <= quantity),
    INDEX idx_books_title (title),
    INDEX idx_books_author (author),
    INDEX idx_books_category (category)
) ENGINE=InnoDB;

-- Library members. Users are deactivated rather than deleted so loan history is preserved.
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    email         VARCHAR(120) NULL UNIQUE,
    phone         VARCHAR(30)  NULL,
    registered_on DATE         NOT NULL,
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    CONSTRAINT chk_users_contact CHECK (email IS NOT NULL OR phone IS NOT NULL),
    INDEX idx_users_name (name)
) ENGINE=InnoDB;

-- One row per borrowing. return_date IS NULL means the loan is still open.
CREATE TABLE IF NOT EXISTS loans (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    book_id     INT  NOT NULL,
    user_id     INT  NOT NULL,
    issue_date  DATE NOT NULL,
    due_date    DATE NOT NULL,
    return_date DATE NULL,
    CONSTRAINT chk_loans_dates CHECK (due_date >= issue_date AND (return_date IS NULL OR return_date >= issue_date)),
    CONSTRAINT fk_loans_book FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
    CONSTRAINT fk_loans_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_loans_book_open (book_id, return_date),
    INDEX idx_loans_user_open (user_id, return_date),
    INDEX idx_loans_due (due_date)
) ENGINE=InnoDB;
