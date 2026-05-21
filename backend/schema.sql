-- ============================================================================
-- SQL SCHEMA FOR SALES PERFORMANCE DASHBOARD
-- ============================================================================
-- This script initializes the database and creates the tables required for
-- the Sales Performance Dashboard project.
--
-- VIVA TALKING POINT:
-- We use a Relational Database (MySQL) with proper Foreign Keys to enforce
-- referential integrity. We also add constraints (e.g., CHECK constraints, NOT NULL)
-- to ensure data quality at the database level.
-- ============================================================================

-- Create the database if it doesn't already exist
CREATE DATABASE IF NOT EXISTS sales_db;
USE sales_db;

-- Drop tables in reverse order of dependencies to avoid Foreign Key violations
DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;

-- 1. CATEGORIES TABLE
-- Stores product category classification (e.g., Electronics, Clothing, etc.)
CREATE TABLE categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 2. PRODUCTS TABLE
-- Stores product specifications and unit prices.
-- category_id acts as a Foreign Key linking to the categories table.
CREATE TABLE products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL UNIQUE,
    category_id INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. SALES (TRANSACTIONS) TABLE
-- Stores individual sales transactions.
-- product_id acts as a Foreign Key linking to the products table.
-- VIVA TALKING POINT:
-- 'total_amount' is stored directly (denormalized) to speed up aggregations,
-- but is calculated as (quantity * product_price) at transaction time.
CREATE TABLE sales (
    sale_id INT AUTO_INCREMENT PRIMARY KEY,
    sale_date DATE NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    total_amount DECIMAL(12, 2) NOT NULL CHECK (total_amount >= 0),
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================================
-- INDEXES FOR PERFORMANCE OPTIMIZATION
-- ============================================================================
-- VIVA TALKING POINT:
-- Indexes are created on columns that are frequently used in WHERE, JOIN,
-- and GROUP BY clauses to speed up query execution times as data grows.
CREATE INDEX idx_sales_date ON sales(sale_date);
CREATE INDEX idx_products_category ON products(category_id);
