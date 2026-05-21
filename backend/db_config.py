import os
import re
import sqlite3
import mysql.connector
from mysql.connector import Error

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================
# VIVA TALKING POINT:
# We use environment variables for database configurations (best practice for
# security), but fall back to standard local defaults for easy setup.
# ============================================================================
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "password")  # Change this to your MySQL password
DB_NAME = os.environ.get("DB_NAME", "sales_db")
DB_ENGINE = os.environ.get("DB_ENGINE", "sqlite").lower()
SQLITE_DB_PATH = os.environ.get(
    "SQLITE_DB_PATH",
    os.path.join(os.path.dirname(__file__), "sales_db.sqlite3")
)

def _prepare_query_for_sqlite(query, params):
    """
    Convert MySQL connector placeholders into sqlite3 placeholders.
    This keeps the Flask endpoint queries database-agnostic for local demos.
    """
    if isinstance(params, dict):
        return re.sub(r"%\((\w+)\)s", r":\1", query), params

    if params:
        return query.replace("%s", "?"), params

    return query, ()

def get_connection():
    """
    Establish a connection to the MySQL database.
    Returns:
        mysql.connector.connection.MySQLConnection object.
    """
    if DB_ENGINE == "sqlite":
        connection = sqlite3.connect(SQLITE_DB_PATH)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    try:
        connection = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        raise e

def execute_query(query, params=None, is_select=True):
    """
    Helper function to safely execute a SQL query.
    Automatically handles connection opening, cursor creation, commits, and cleanup.
    
    VIVA TALKING POINT:
    By wrapping database operations in a try-except-finally block, we prevent
    resource leaks (dangling connections) and handle database errors gracefully.
    We also use dictionary=True cursors, which automatically format query rows
    as Python dictionaries (e.g., {'column': value}), making them perfect for
    direct conversion to JSON in REST APIs.
    
    Args:
        query (str): The SQL query text.
        params (tuple/dict): Query parameters to bind (helps prevent SQL Injection).
        is_select (bool): True if reading data, False if writing (INSERT/UPDATE/DELETE).
        
    Returns:
        list of dicts (if is_select=True) or the last inserted ID/affected row count.
    """
    connection = None
    cursor = None
    try:
        connection = get_connection()

        if DB_ENGINE == "sqlite":
            sqlite_query, sqlite_params = _prepare_query_for_sqlite(query, params)
            cursor = connection.cursor()
            cursor.execute(sqlite_query, sqlite_params)

            if is_select:
                return [dict(row) for row in cursor.fetchall()]

            connection.commit()
            return {
                "affected_rows": cursor.rowcount,
                "last_insert_id": cursor.lastrowid
            }

        # dictionary=True makes cursor return dictionary records instead of tuples
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute(query, params or ())
        
        if is_select:
            result = cursor.fetchall()
            return result
        else:
            connection.commit()
            return {
                "affected_rows": cursor.rowcount,
                "last_insert_id": cursor.lastrowid
            }
            
    except (Error, sqlite3.Error) as e:
        print(f"Database Query Error: {e}")
        if connection and not is_select:
            connection.rollback()  # Rollback changes in case of transaction error
        raise e
        
    finally:
        # Crucial step: close connection/cursor resources regardless of success/failure
        if cursor:
            cursor.close()
        if connection:
            if DB_ENGINE == "sqlite":
                connection.close()
            elif connection.is_connected():
                connection.close()
