import csv
import random
import os
from datetime import datetime, timedelta
import mysql.connector
from mysql.connector import Error

# Import the database config
from db_config import DB_ENGINE, DB_NAME, get_connection

# ============================================================================
# SAMPLE DATA CONFIGURATION
# ============================================================================
# Define the lookup lists for categories and products.
# Format: { category_name: [(product_name, unit_price), ...] }
RAW_DATA = {
    "Electronics": [
        ("Laptop Pro 15", 1200.00),
        ("Smartphone X", 799.00),
        ("Noise-Cancelling Headphones", 150.00),
        ("Smart Watch 4", 220.00)
    ],
    "Apparel": [
        ("Classic Blue Jeans", 45.00),
        ("Premium Cotton T-Shirt", 20.00),
        ("Winter Wool Jacket", 110.00),
        ("Athletic Running Shoes", 85.00)
    ],
    "Home & Living": [
        ("Ergonomic Office Chair", 160.00),
        ("LED Desk Lamp", 35.00),
        ("Ceramic Coffee Mug", 12.00),
        ("Memory Foam Pillow", 25.00)
    ],
    "Sports & Outdoors": [
        ("Non-Slip Yoga Mat", 30.00),
        ("Stainless Steel Water Bottle", 18.00),
        ("Adjustable Dumbbell Set", 90.00),
        ("All-Weather Backpack", 55.00)
    ]
}

def create_schema_if_missing():
    """
    Checks if the required tables exist. If they do not, runs the SQL script
    schema.sql to create them. This ensures the project runs out-of-the-box!
    """
    if DB_ENGINE == "sqlite":
        conn = get_connection()
        cursor = conn.cursor()
        cursor.executescript(
            """
            DROP TABLE IF EXISTS sales;
            DROP TABLE IF EXISTS products;
            DROP TABLE IF EXISTS categories;

            CREATE TABLE categories (
                category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE products (
                product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL UNIQUE,
                category_id INTEGER NOT NULL,
                price REAL NOT NULL CHECK (price >= 0),
                FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE CASCADE
            );

            CREATE TABLE sales (
                sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_date TEXT NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                total_amount REAL NOT NULL CHECK (total_amount >= 0),
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            );

            CREATE INDEX idx_sales_date ON sales(sale_date);
            CREATE INDEX idx_products_category ON products(category_id);
            """
        )
        conn.commit()
        cursor.close()
        conn.close()
        print("SQLite schema initialized successfully!")
        return

    try:
        # Connect without selecting database first to create it if missing
        from db_config import DB_HOST, DB_USER, DB_PASSWORD
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        conn.commit()
        cursor.close()
        conn.close()
        
        # Connect to target DB and check tables
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")
        tables = [t[0] for t in cursor.fetchall()]
        
        if "categories" not in tables or "products" not in tables or "sales" not in tables:
            print("Database tables missing. Re-initializing schema from schema.sql...")
            schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
            
            with open(schema_path, "r") as f:
                schema_sql = f.read()
                
            # mysql-connector allows executing multi-statement scripts via iterator
            results = cursor.execute(schema_sql, multi=True)
            for r in results:
                pass # Consume results to finalize execution
                
            conn.commit()
            print("Schema initialized successfully!")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"WARNING: Schema initialization check failed: {e}")
        print("Please ensure your MySQL service is running and credentials in db_config.py are correct.")

def seed_database():
    """
    Generates and seeds sample data into categories, products, and sales tables.
    Also exports the generated data as a CSV file for manual inspection.
    
    VIVA TALKING POINT:
    By writing a seeding script, we establish reproducible environments. We populate
    the lookup tables (categories, products) first to obtain correct Foreign Keys,
    and then populate the transactional table (sales) using those keys.
    """
    create_schema_if_missing()
    
    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Clear existing data to prevent duplicate seed entries
        if DB_ENGINE == "sqlite":
            cursor.execute("DELETE FROM sales;")
            cursor.execute("DELETE FROM products;")
            cursor.execute("DELETE FROM categories;")
            cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('sales', 'products', 'categories');")
        else:
            # SET FOREIGN_KEY_CHECKS=0 allows us to truncate safely
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
            cursor.execute("TRUNCATE TABLE sales;")
            cursor.execute("TRUNCATE TABLE products;")
            cursor.execute("TRUNCATE TABLE categories;")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
        connection.commit()
        print("Cleared existing table records.")

        # 1. Seed Categories & Products
        inserted_products = []  # List of tuples: (product_id, product_name, category_name, price)
        
        for category_name, products_list in RAW_DATA.items():
            # Insert category
            cursor.execute(
                "INSERT INTO categories (category_name) VALUES (?)"
                if DB_ENGINE == "sqlite"
                else "INSERT INTO categories (category_name) VALUES (%s)",
                (category_name,)
            )
            category_id = cursor.lastrowid
            
            for product_name, price in products_list:
                # Insert product linked to category
                cursor.execute(
                    """
                    INSERT INTO products (product_name, category_id, price) 
                    VALUES (?, ?, ?)
                    """
                    if DB_ENGINE == "sqlite"
                    else """
                    INSERT INTO products (product_name, category_id, price) 
                    VALUES (%s, %s, %s)
                    """,
                    (product_name, category_id, price)
                )
                product_id = cursor.lastrowid
                inserted_products.append((product_id, product_name, category_name, price))
                
        connection.commit()
        print(f"Seeded {len(RAW_DATA)} categories and {len(inserted_products)} products.")

        # 2. Generate Random Sales (Past 180 Days)
        print("Generating random sales data...")
        sales_records_to_db = []  # For SQL batch insert
        sales_records_to_csv = [] # For saving to CSV file
        
        num_sales_records = 300
        start_date = datetime.now() - timedelta(days=180)
        
        for i in range(num_sales_records):
            # Select random product
            product_id, name, category, price = random.choice(inserted_products)
            
            # Select random quantity between 1 and 5
            quantity = random.randint(1, 5)
            total_amount = float(price * quantity)
            
            # Select random date in the last 180 days
            random_days = random.randint(0, 180)
            sale_date = (start_date + timedelta(days=random_days)).date()
            sale_date_value = sale_date.strftime("%Y-%m-%d") if DB_ENGINE == "sqlite" else sale_date
            
            # Append database format (sale_date, product_id, quantity, total_amount)
            sales_records_to_db.append((sale_date_value, product_id, quantity, total_amount))
            
            # Append CSV format (sale_date, product_name, category_name, quantity, price, total_amount)
            sales_records_to_csv.append({
                "sale_date": sale_date.strftime("%Y-%m-%d"),
                "product_name": name,
                "category_name": category,
                "quantity": quantity,
                "price": price,
                "total_amount": total_amount
            })

        # Batch insert sales to database for high efficiency (viva optimization talking point!)
        insert_sales_query = """
            INSERT INTO sales (sale_date, product_id, quantity, total_amount) 
            VALUES (?, ?, ?, ?)
        """ if DB_ENGINE == "sqlite" else """
            INSERT INTO sales (sale_date, product_id, quantity, total_amount) 
            VALUES (%s, %s, %s, %s)
        """
        cursor.executemany(insert_sales_query, sales_records_to_db)
        connection.commit()
        print(f"Seeded {num_sales_records} sales transactions into {DB_ENGINE} successfully.")

        # 3. Write data to a backup CSV file
        csv_filename = os.path.join(os.path.dirname(__file__), "sample_sales.csv")
        fieldnames = ["sale_date", "product_name", "category_name", "quantity", "price", "total_amount"]
        
        with open(csv_filename, mode="w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(sales_records_to_csv)
            
        print(f"Exported sample sales transactions to CSV: {csv_filename}")
        
    except (Error, Exception) as e:
        print(f"An error occurred during database seeding: {e}")
        print("\nFix details:")
        if DB_ENGINE == "sqlite":
            print("1. Ensure the backend directory is writable.")
            print("2. Delete backend/sales_db.sqlite3 and rerun this script if the file is corrupted.")
        else:
            print("1. Ensure MySQL is running.")
            print("2. Check host, username, and password parameters in backend/db_config.py.")
        
    finally:
        if 'connection' in locals():
            cursor.close()
            if DB_ENGINE == "sqlite" or connection.is_connected():
                connection.close()

if __name__ == "__main__":
    seed_database()
