# Full-Stack Sales Performance Dashboard

A beginner-friendly, drop-in-ready Sales Performance Dashboard project. This project implements a Python-based full-stack architecture featuring a **Flask REST API backend**, a **Streamlit visualization frontend**, and a **MySQL relational database**.

It is structured specifically to serve as a simple, high-performing codebase that is easy to explain during a academic/project viva exam.

---

## 1. Architecture & Data Flow

* **Client-Server Separation**: The frontend (Streamlit) has zero direct database contact. It operates entirely by making REST HTTP requests (GET and POST) with JSON payloads to the Flask API.
* **Database Aggregation**: All critical calculations (aggregations, sums, joins) are computed inside MySQL for optimal speed, using structured query logic instead of sorting in Python.
* **SQL Injection Protection**: All queries are parameterized (`%s` or named placeholders `%(...)s`) instead of using string formatting (`f"..."`).
* **Cross-Origin Resource Sharing (CORS)**: Handled on the Flask server using the `flask-cors` extension to allow local Streamlit pages to query the backend.

---

## 2. Directory Structure

```
sales_dashboard/
├── backend/
│   ├── app.py              # Main Flask server exposing REST API endpoints
│   ├── db_config.py        # MySQL database connections & safe execution helper
│   ├── schema.sql          # DDL commands to create categories, products, & sales tables
│   └── seed_data.py        # Python script to generate mock sales & seed the database
├── frontend/
│   └── dashboard.py        # Multi-page Streamlit application with custom metrics and charts
├── requirements.txt        # Combined Python dependencies
└── README.md               # Setup and execution instructions (this file)
```

---

## 3. Setup & Running Instructions

### Prerequisites
* Python 3.8 or higher installed.
* MySQL Server installed and running locally.

### Step 1: Clone or Copy the Files
Place all files inside your project directory as shown in the directory structure.

### Step 2: Install Python Libraries
Open a terminal in the root folder of the project and run:
```bash
pip install -r requirements.txt
```

### Step 3: Configure Database Credentials
Open `backend/db_config.py` in an editor and update the credentials to match your MySQL database credentials:
```python
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "your_actual_mysql_password_here"  # Update this!
DB_NAME = "sales_db"
```

### Step 4: Seed and Setup the Database
Run the data seeding script. This script connects to your MySQL server, creates the `sales_db` database automatically, creates the tables (`schema.sql`), and generates ~300 mock sales records spanning the last 6 months. It also generates a backup CSV named `sample_sales.csv`.
```bash
python backend/seed_data.py
```
*Note: If you run this command and see an error, make sure your MySQL server is running and the credentials in `db_config.py` are correct.*

### Step 5: Start the Flask Backend API Server
In your terminal, execute:
```bash
python backend/app.py
```
This runs the Flask server on `http://localhost:5000`. Keep this terminal window open.

### Step 6: Start the Streamlit Frontend Dashboard
Open a **new terminal window** in the project directory and run:
```bash
streamlit run frontend/dashboard.py
```
This will automatically launch the web dashboard in your browser at `http://localhost:8501`.

---

## 4. Optional: Upload Code to GitHub (No Git required)

If you don't have Git installed, you can upload this repository to GitHub automatically:
1. Generate a **GitHub Personal Access Token (PAT)**:
   - Go to GitHub > Settings > Developer Settings > Personal Access Tokens > Tokens (classic).
   - Click "Generate new token" and ensure you select the **`repo`** scope.
2. Run the uploader script in your project folder:
   ```bash
   python github_uploader.py
   ```
3. Enter your GitHub username and Personal Access Token (PAT) when prompted. The script will automatically create the new repository and upload the files via the GitHub API.

---


## 4. API Endpoints Behavior & JSON Formats

All GET endpoints accept optional URL query parameters:
* `start_date` (format: `YYYY-MM-DD`)
* `end_date` (format: `YYYY-MM-DD`)
* `category_id` (Integer ID or `"all"`)

### GET `/api/summary`
Calculates aggregated high-level KPIs.
* **Example Output**:
  ```json
  {
    "average_order_value": 78.42,
    "total_orders": 300,
    "total_quantity": 894,
    "total_revenue": 23526.0
  }
  ```

### GET `/api/top-products`
Fetches top products by total sales revenue. Accept `limit` query param (default 5).
* **Example Output**:
  ```json
  [
    {
      "category_name": "Electronics",
      "product_name": "Laptop Pro 15",
      "total_quantity": 42,
      "total_revenue": 50400.0
    }
  ]
  ```

### GET `/api/sales-trend`
Provides day-wise sales history.
* **Example Output**:
  ```json
  [
    {"date": "2026-05-18", "orders": 3, "revenue": 240.0},
    {"date": "2026-05-19", "orders": 1, "revenue": 1200.0}
  ]
  ```

### GET `/api/categories`
Provides product category market shares.
* **Example Output**:
  ```json
  [
    {"category_name": "Electronics", "percentage": 58.4, "revenue": 34000.0},
    {"category_name": "Apparel", "percentage": 41.6, "revenue": 24200.0}
  ]
  ```

### POST `/api/sales`
Used to insert a transaction. Calculates final total amount automatically based on the product price.
* **Request JSON Payload**:
  ```json
  {
    "product_id": 1,
    "sale_date": "2026-05-20",
    "quantity": 2
  }
  ```
* **Response JSON**:
  ```json
  {
    "message": "Sale transaction recorded successfully!",
    "sale_id": 301,
    "total_amount": 2400.0
  }
  ```

---

## 5. Viva Exam Preparation Guide (Talking Points)

When presenting this project in a viva, emphasize the following core concepts:

1. **How is the frontend separated from the backend?**
   Explain that the Streamlit application does not communicate with the database. If we replace the Streamlit app with an Android App or React Web App, the backend Flask API code would remain exactly the same. This is the **decoupling/modular** principle.
   
2. **How do you prevent SQL Injection?**
   Point to the SQL queries in `app.py` and `db_config.py`. Emphasize that we use `%s` placeholder formatting. MySQL connector compiles the query template and then safely binds user inputs as pure values, stripping out malicious SQL characters.

3. **What database normalization did you perform?**
   * **Categories Table**: Created to prevent repeating string categories.
   * **Products Table**: Holds name and unit price.
   * **Sales Table**: Linked to products table via a Foreign Key (`product_id`). This avoids storing product prices or names multiple times.
   
4. **How are connections handled?**
   Point to the `execute_query` utility in `db_config.py`. Highlight that connections are opened dynamically, managed with safe try-except-finally blocks, and **always closed** immediately after query execution to save system resources.

---

## 6. MVP Scope & Future Enhancements Plan

### Current MVP Scope
* 3 interactive frontend pages (Dashboard, Data Grid Explorer, Sales Record Creation Form).
* Automated seeding script to set up schema and dummy data instantly.
* Parameter-based REST endpoints.

### Step-by-Step Enhancement Plan (Future Scope)
1. **User Authentication**: Add a JWT (JSON Web Token) or session-based login screen to restrict backend access.
2. **Server-Side Pagination**: Currently, the `/api/sales` endpoint returns all records matching filters. In production, we would implement `LIMIT` and `OFFSET` query parameters to fetch data in small pages (e.g., 50 records at a time) for speed.
3. **Advanced Filters**: Add filtering by specific products, customer types, or payment methods.
4. **Export formats**: Expand from CSV downloads to Excel sheets and automated PDF reports.
