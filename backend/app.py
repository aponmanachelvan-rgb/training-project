from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, date
import os
import db_config

app = Flask(__name__)

# ============================================================================
# CORS (Cross-Origin Resource Sharing) SETUP
# ============================================================================
# VIVA TALKING POINT:
# By default, browsers prevent scripts running on one origin (e.g. Streamlit on port 8501)
# from making API requests to another origin (e.g. Flask on port 5000).
# Enabling CORS allows our Streamlit frontend to communicate with our Flask backend.
CORS(app)

def serialize_date(val):
    """
    Helper function to convert date/datetime objects to string format.
    Standard Python json encoder does not support date objects directly.
    """
    if isinstance(val, (date, datetime)):
        return val.strftime("%Y-%m-%d")
    return val

def build_where_clause(param_prefix=""):
    """
    Utility function to build the SQL WHERE clause dynamically based on
    URL query parameters. This is used by almost all dashboard API endpoints.
    
    VIVA TALKING POINT:
    By building the query parameters dynamically, we reuse filtering logic.
    Most importantly, we use NAMED placeholders (e.g., %(start_date)s) rather than
    concatenating variables directly. This protects the app from SQL Injection.
    """
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    category_id = request.args.get("category_id")
    
    where_parts = []
    params = {}
    
    if start_date:
        where_parts.append(f"{param_prefix}sale_date >= %(start_date)s")
        params["start_date"] = start_date
        
    if end_date:
        where_parts.append(f"{param_prefix}sale_date <= %(end_date)s")
        params["end_date"] = end_date
        
    # 'all' is sent by Streamlit when the user doesn't want to filter by category
    if category_id and category_id.lower() != "all":
        where_parts.append("p.category_id = %(category_id)s")
        params["category_id"] = int(category_id)
        
    where_clause = " AND ".join(where_parts)
    if where_clause:
        where_clause = " WHERE " + where_clause
        
    return where_clause, params

# ============================================================================
# ENDPOINTS
# ============================================================================

@app.route("/api/filters/categories", methods=["GET"])
def get_filter_categories():
    """
    Fetches all available categories to populate the dropdown filters in UI.
    JSON Output:
        [
            {"category_id": 1, "category_name": "Electronics"},
            {"category_id": 2, "category_name": "Apparel"}
        ]
    """
    query = "SELECT category_id, category_name FROM categories ORDER BY category_name;"
    try:
        categories = db_config.execute_query(query, is_select=True)
        return jsonify(categories), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/summary", methods=["GET"])
def get_summary():
    """
    Calculates high-level KPI cards data: Total Revenue, Total Orders, 
    Average Order Value, and Total Quantity Sold.
    JSON Output:
        {
            "total_revenue": 125430.50,
            "total_orders": 342,
            "average_order_value": 366.75,
            "total_quantity": 890
        }
    """
    where_clause, params = build_where_clause("s.")
    
    # SQL query aggregates KPIs in one scan for performance
    query = f"""
        SELECT 
            COALESCE(SUM(s.total_amount), 0) AS total_revenue,
            COUNT(s.sale_id) AS total_orders,
            COALESCE(AVG(s.total_amount), 0) AS average_order_value,
            COALESCE(SUM(s.quantity), 0) AS total_quantity
        FROM sales s
        INNER JOIN products p ON s.product_id = p.product_id
        {where_clause}
    """
    try:
        result = db_config.execute_query(query, params, is_select=True)
        # Result is list containing one row dict
        summary = result[0] if result else {
            "total_revenue": 0, "total_orders": 0, "average_order_value": 0, "total_quantity": 0
        }
        
        # Float conversions for JSON compatibility
        summary["total_revenue"] = float(summary["total_revenue"])
        summary["average_order_value"] = float(summary["average_order_value"])
        summary["total_quantity"] = int(summary["total_quantity"])
        
        return jsonify(summary), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/top-products", methods=["GET"])
def get_top_products():
    """
    Fetches the top N selling products based on total revenue generated.
    JSON Output:
        [
            {"product_name": "Laptop Pro 15", "category_name": "Electronics", "total_quantity": 45, "total_revenue": 54000.00},
            ...
        ]
    """
    where_clause, params = build_where_clause("s.")
    
    # Read user-defined limit, defaults to 5
    limit_val = request.args.get("limit", 5)
    try:
        limit_val = int(limit_val)
    except ValueError:
        limit_val = 5
        
    params["limit"] = limit_val
    
    query = f"""
        SELECT 
            p.product_name,
            c.category_name,
            SUM(s.quantity) AS total_quantity,
            SUM(s.total_amount) AS total_revenue
        FROM sales s
        INNER JOIN products p ON s.product_id = p.product_id
        INNER JOIN categories c ON p.category_id = c.category_id
        {where_clause}
        GROUP BY p.product_id, p.product_name, c.category_name
        ORDER BY total_revenue DESC
        LIMIT %(limit)s
    """
    try:
        products = db_config.execute_query(query, params, is_select=True)
        for prod in products:
            prod["total_revenue"] = float(prod["total_revenue"])
            prod["total_quantity"] = int(prod["total_quantity"])
        return jsonify(products), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/sales-trend", methods=["GET"])
def get_sales_trend():
    """
    Fetches the sales trend aggregated by date.
    JSON Output:
        [
            {"date": "2026-01-01", "revenue": 1420.00, "orders": 5},
            ...
        ]
    """
    where_clause, params = build_where_clause("s.")
    
    query = f"""
        SELECT 
            s.sale_date AS date_label,
            SUM(s.total_amount) AS revenue,
            COUNT(s.sale_id) AS orders
        FROM sales s
        INNER JOIN products p ON s.product_id = p.product_id
        {where_clause}
        GROUP BY s.sale_date
        ORDER BY s.sale_date ASC
    """
    try:
        trend_data = db_config.execute_query(query, params, is_select=True)
        formatted_trend = []
        for row in trend_data:
            formatted_trend.append({
                "date": serialize_date(row["date_label"]),
                "revenue": float(row["revenue"]),
                "orders": int(row["orders"])
            })
        return jsonify(formatted_trend), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/categories", methods=["GET"])
def get_categories_breakdown():
    """
    Fetches categories breakdown showing total sales revenue and percentage contribution.
    JSON Output:
        [
            {"category_name": "Electronics", "revenue": 85000.00, "percentage": 67.8},
            ...
        ]
    """
    where_clause, params = build_where_clause("s.")
    
    query = f"""
        SELECT 
            c.category_name,
            SUM(s.total_amount) AS revenue
        FROM sales s
        INNER JOIN products p ON s.product_id = p.product_id
        INNER JOIN categories c ON p.category_id = c.category_id
        {where_clause}
        GROUP BY c.category_id, c.category_name
        ORDER BY revenue DESC
    """
    try:
        data = db_config.execute_query(query, params, is_select=True)
        total_overall = sum(float(row["revenue"]) for row in data)
        
        breakdown = []
        for row in data:
            rev = float(row["revenue"])
            pct = round((rev / total_overall * 100), 2) if total_overall > 0 else 0.0
            breakdown.append({
                "category_name": row["category_name"],
                "revenue": rev,
                "percentage": pct
            })
        return jsonify(breakdown), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/products", methods=["GET"])
def get_products():
    """
    Fetches the catalog of products (used for the form dropdown).
    JSON Output:
        [
            {"product_id": 1, "product_name": "Laptop Pro 15", "price": 1200.00},
            ...
        ]
    """
    query = "SELECT product_id, product_name, price FROM products ORDER BY product_name;"
    try:
        products = db_config.execute_query(query, is_select=True)
        for p in products:
            p["price"] = float(p["price"])
        return jsonify(products), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/sales", methods=["GET", "POST"])
def manage_sales():
    """
    GET: Returns a raw list of transactions matching the filters (for the Data Explorer table).
    POST: Inserts a new sales transaction.
    """
    if request.method == "POST":
        data = request.json
        product_id = data.get("product_id")
        sale_date = data.get("sale_date")
        quantity = data.get("quantity")
        
        if not all([product_id, sale_date, quantity]):
            return jsonify({"error": "Missing required fields: product_id, sale_date, quantity"}), 400
            
        try:
            quantity = int(quantity)
            if quantity <= 0:
                return jsonify({"error": "Quantity must be greater than zero"}), 400
                
            # Fetch product price from database to compute total amount
            prod_query = "SELECT price FROM products WHERE product_id = %s"
            prod_res = db_config.execute_query(prod_query, (product_id,), is_select=True)
            if not prod_res:
                return jsonify({"error": "Product not found"}), 404
                
            price = float(prod_res[0]["price"])
            total_amount = price * quantity
            
            # Insert the new sale record
            insert_query = """
                INSERT INTO sales (sale_date, product_id, quantity, total_amount)
                VALUES (%s, %s, %s, %s)
            """
            insert_res = db_config.execute_query(
                insert_query, 
                (sale_date, product_id, quantity, total_amount), 
                is_select=False
            )
            
            return jsonify({
                "message": "Sale transaction recorded successfully!",
                "sale_id": insert_res["last_insert_id"],
                "total_amount": total_amount
            }), 201
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    else:
        # GET request: return raw transactional table with product details
        where_clause, params = build_where_clause("s.")
        query = f"""
            SELECT 
                s.sale_id,
                s.sale_date,
                p.product_name,
                c.category_name,
                s.quantity,
                p.price AS unit_price,
                s.total_amount
            FROM sales s
            INNER JOIN products p ON s.product_id = p.product_id
            INNER JOIN categories c ON p.category_id = c.category_id
            {where_clause}
            ORDER BY s.sale_date DESC, s.sale_id DESC
        """
        try:
            raw_sales = db_config.execute_query(query, params, is_select=True)
            for sale in raw_sales:
                sale["sale_date"] = serialize_date(sale["sale_date"])
                sale["unit_price"] = float(sale["unit_price"])
                sale["total_amount"] = float(sale["total_amount"])
                sale["quantity"] = int(sale["quantity"])
            return jsonify(raw_sales), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    # Run the server on port 5000 in debug mode for development
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=5000, debug=debug_mode, use_reloader=debug_mode)
