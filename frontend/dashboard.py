import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

# ============================================================================
# STREAMLIT CONFIGURATION
# ============================================================================
st.set_page_config(
    page_title="Sales Performance Insights",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Backend REST API URL
API_BASE_URL = "http://localhost:5000/api"

# Inject Custom CSS for a professional look and custom cards
st.markdown(
    """
    <style>
    /* Styling the title and headers */
    h1 {
        font-family: 'Outfit', 'Inter', sans-serif;
        font-weight: 800;
        color: #1e293b;
        margin-bottom: 25px !important;
    }
    h2, h3 {
        font-family: 'Outfit', 'Inter', sans-serif;
        font-weight: 600;
        color: #334155;
    }
    /* Simple Card Styles */
    .kpi-container {
        display: flex;
        gap: 15px;
        margin-bottom: 25px;
    }
    .kpi-card {
        flex: 1;
        background: white;
        padding: 20px 25px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
        border: 1px solid #e2e8f0;
        transition: transform 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
    }
    </style>
    """,
    unsafe_allow_html=True
)

def render_kpi_card(title, value, color_gradient):
    """
    Helper function to render a clean, custom CSS KPI card.
    VIVA TALKING POINT:
    Instead of using standard basic Streamlit metrics, we use HTML injection
    with inline CSS to create a premium card layout with gradients and shadows.
    """
    return f"""
    <div style="
        background: {color_gradient};
        padding: 20px 25px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
        border-left: 5px solid rgba(0,0,0,0.15);
        color: white;
        margin-bottom: 15px;
    ">
        <span style="font-size: 0.85rem; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; opacity: 0.85;">{title}</span>
        <div style="font-size: 2rem; font-weight: 800; margin-top: 5px; letter-spacing: -0.5px;">{value}</div>
    </div>
    """

# ============================================================================
# API UTILITIES (COMMUNICATION LAYER)
# ============================================================================
# VIVA TALKING POINT:
# We isolate all backend API requests into helper functions. We implement
# defensive programming by catching ConnectionErrors and returning user-friendly warnings
# if the Flask server is not running.
# ============================================================================

def fetch_categories():
    try:
        response = requests.get(f"{API_BASE_URL}/filters/categories")
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.ConnectionError:
        return None
    return []

def fetch_summary(params):
    try:
        response = requests.get(f"{API_BASE_URL}/summary", params=params)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.ConnectionError:
        return None
    return {}

def fetch_top_products(params):
    try:
        response = requests.get(f"{API_BASE_URL}/top-products", params=params)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.ConnectionError:
        return None
    return []

def fetch_sales_trend(params):
    try:
        response = requests.get(f"{API_BASE_URL}/sales-trend", params=params)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.ConnectionError:
        return None
    return []

def fetch_categories_breakdown(params):
    try:
        response = requests.get(f"{API_BASE_URL}/categories", params=params)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.ConnectionError:
        return None
    return []

def fetch_raw_sales(params):
    try:
        response = requests.get(f"{API_BASE_URL}/sales", params=params)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.ConnectionError:
        return None
    return []

def fetch_products_catalog():
    try:
        response = requests.get(f"{API_BASE_URL}/products")
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.ConnectionError:
        return None
    return []

# ============================================================================
# MAIN APPLICATION LAYOUT
# ============================================================================

# Step 1: Health Check / Backend Status verification
categories_list = fetch_categories()

if categories_list is None:
    st.error("### ⚠️ API Server Offline")
    st.markdown(
        """
        The Streamlit dashboard cannot connect to the Flask API backend at `http://localhost:5000`.
        
        **How to resolve this:**
        1. Open a new terminal.
        2. Navigate to the project folder.
        3. Start the Flask backend:
           ```bash
           python backend/app.py
           ```
        4. Once the API server is online, refresh this page.
        """
    )
    st.stop()

# Sidebar Navigation (Multi-page simulation)
st.sidebar.image("https://img.icons8.com/clouds/100/combo-chart.png", width=70)
st.sidebar.title("Sales Portal")
page = st.sidebar.radio(
    "Navigate", 
    ["📈 Sales Dashboard", "🔍 Transaction Explorer", "➕ Record New Sale"]
)

# Shared Sidebar Filters (Only relevant for Dashboard and Explorer pages)
if page in ["📈 Sales Dashboard", "🔍 Transaction Explorer"]:
    st.sidebar.markdown("---")
    st.sidebar.subheader("Filters")
    
    # 1. Date Filters
    default_start = datetime.now() - timedelta(days=180)
    default_end = datetime.now()
    
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(default_start.date(), default_end.date()),
        min_value=datetime(2020, 1, 1).date(),
        max_value=datetime(2030, 12, 31).date()
    )
    
    # Extract start and end dates
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_dt, end_dt = date_range
    else:
        start_dt = default_start.date()
        end_dt = default_end.date()
        
    # 2. Category Filter
    # Map category names to IDs, adding "All Categories" option
    category_options = {"All Categories": "all"}
    for cat in categories_list:
        category_options[cat["category_name"]] = cat["category_id"]
        
    selected_category_name = st.sidebar.selectbox("Category", list(category_options.keys()))
    selected_category_id = category_options[selected_category_name]
    
    # Consolidate filters for API parameters
    api_params = {
        "start_date": start_dt.strftime("%Y-%m-%d"),
        "end_date": end_dt.strftime("%Y-%m-%d"),
        "category_id": selected_category_id
    }

# ============================================================================
# PAGE 1: SALES DASHBOARD OVERVIEW
# ============================================================================
if page == "📈 Sales Dashboard":
    st.title("Sales Performance Dashboard")
    st.markdown("Real-time monitoring of revenue, products, and categories sales trends.")
    
    # Fetch Data from API
    summary = fetch_summary(api_params)
    sales_trend = fetch_sales_trend(api_params)
    top_products = fetch_top_products(api_params)
    categories_breakdown = fetch_categories_breakdown(api_params)
    
    # 1. Row of KPI Metric Cards
    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        st.markdown(
            render_kpi_card(
                "Total Revenue", 
                f"${summary.get('total_revenue', 0.0):,.2f}", 
                "linear-gradient(135deg, #6366f1, #4f46e5)"
            ), 
            unsafe_allow_html=True
        )
    with kpi_cols[1]:
        st.markdown(
            render_kpi_card(
                "Total Transactions", 
                f"{summary.get('total_orders', 0):,}", 
                "linear-gradient(135deg, #10b981, #059669)"
            ), 
            unsafe_allow_html=True
        )
    with kpi_cols[2]:
        st.markdown(
            render_kpi_card(
                "Average Order Value", 
                f"${summary.get('average_order_value', 0.0):,.2f}", 
                "linear-gradient(135deg, #f59e0b, #d97706)"
            ), 
            unsafe_allow_html=True
        )
    with kpi_cols[3]:
        st.markdown(
            render_kpi_card(
                "Items Sold", 
                f"{summary.get('total_quantity', 0):,}", 
                "linear-gradient(135deg, #ec4899, #db2777)"
            ), 
            unsafe_allow_html=True
        )
        
    st.markdown("---")
    
    # 2. Main Row: Sales Trend (Line Chart)
    st.subheader("Sales Revenue Trend Over Time")
    if sales_trend:
        df_trend = pd.DataFrame(sales_trend)
        df_trend["date"] = pd.to_datetime(df_trend["date"])
        
        # Plotly Area Chart
        fig_trend = px.area(
            df_trend, 
            x="date", 
            y="revenue", 
            labels={"date": "Transaction Date", "revenue": "Revenue ($)"},
            template="plotly_white",
            color_discrete_sequence=["#6366f1"]
        )
        fig_trend.update_layout(height=350, margin=dict(l=20, r=20, t=10, b=20))
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.warning("No sales transactions found for the selected filter criteria.")
        
    st.markdown("---")
    
    # 3. Bottom Row: Top Products (Bar Chart) & Category Breakdown (Pie/Donut Chart)
    col_left, col_right = st.columns(2)
    
    with col_left:
        st.subheader("🏆 Top 5 Selling Products by Revenue")
        if top_products:
            df_products = pd.DataFrame(top_products)
            
            # Plotly horizontal bar chart for products
            fig_products = px.bar(
                df_products,
                y="product_name",
                x="total_revenue",
                orientation="h",
                color="total_revenue",
                color_continuous_scale="Viridis",
                labels={"product_name": "Product", "total_revenue": "Revenue ($)"},
                template="plotly_white"
            )
            fig_products.update_layout(yaxis={'categoryorder':'total ascending'}, height=300, coloraxis_showscale=False)
            st.plotly_chart(fig_products, use_container_width=True)
        else:
            st.warning("No product statistics available.")
            
    with col_right:
        st.subheader("🍕 Category Revenue Share")
        if categories_breakdown:
            df_cat = pd.DataFrame(categories_breakdown)
            
            # Plotly donut chart
            fig_donut = px.pie(
                df_cat,
                values="revenue",
                names="category_name",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Pastel,
                template="plotly_white"
            )
            fig_donut.update_layout(height=300, legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5))
            st.plotly_chart(fig_donut, use_container_width=True)
        else:
            st.warning("No category statistics available.")

# ============================================================================
# PAGE 2: DETAILED TRANSACTION EXPLORER
# ============================================================================
elif page == "🔍 Transaction Explorer":
    st.title("Transaction Explorer")
    st.markdown("Inspect, search, and download raw sales transaction records matching your filters.")
    
    raw_sales_data = fetch_raw_sales(api_params)
    
    if raw_sales_data:
        df_sales = pd.DataFrame(raw_sales_data)
        
        # Format columns for display
        df_sales.rename(columns={
            "sale_id": "Sale ID",
            "sale_date": "Date",
            "product_name": "Product Name",
            "category_name": "Category",
            "quantity": "Quantity",
            "unit_price": "Unit Price ($)",
            "total_amount": "Total Amount ($)"
        }, inplace=True)
        
        # Display search filter
        search_query = st.text_input("🔍 Search by Product Name or Category", "")
        if search_query:
            df_sales = df_sales[
                df_sales["Product Name"].str.contains(search_query, case=False) |
                df_sales["Category"].str.contains(search_query, case=False)
            ]
            
        # Summary description
        st.write(f"Showing **{len(df_sales)}** records matching the active criteria.")
        
        # Streamlit interactive dataframe
        st.dataframe(df_sales, use_container_width=True, hide_index=True)
        
        # Export option
        csv_data = df_sales.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download Data as CSV",
            data=csv_data,
            file_name=f"sales_export_{start_dt}_{end_dt}.csv",
            mime="text/csv",
            key="download-csv"
        )
    else:
        st.warning("No transactions found for the selected parameters.")

# ============================================================================
# PAGE 3: DATA ENTRY (RECORD NEW TRANSACTION)
# ============================================================================
elif page == "➕ Record New Sale":
    st.title("Record New Sale")
    st.markdown("Enter details of a new transaction. The calculated total will be saved to the database.")
    
    # Fetch list of products to populate dropdown
    products_catalog = fetch_products_catalog()
    
    if not products_catalog:
        st.error("Could not fetch product catalog from backend. Please ensure the backend and DB are functioning.")
    else:
        # Create product mapping dict for the dropdown selection
        product_options = {p["product_name"]: p for p in products_catalog}
        
        with st.form("new_sale_form", clear_on_submit=True):
            selected_prod_name = st.selectbox("Select Product", list(product_options.keys()))
            selected_product = product_options[selected_prod_name]
            
            # Display unit price as informational label
            st.info(f"Unit Price: **${selected_product['price']:.2f}**")
            
            quantity = st.number_input("Quantity Sold", min_value=1, step=1, value=1)
            sale_date = st.date_input("Transaction Date", value=datetime.now().date())
            
            submitted = st.form_submit_button("Submit Transaction")
            
            if submitted:
                # Prepare payload
                payload = {
                    "product_id": selected_product["product_id"],
                    "sale_date": sale_date.strftime("%Y-%m-%d"),
                    "quantity": quantity
                }
                
                try:
                    response = requests.post(f"{API_BASE_URL}/sales", json=payload)
                    
                    if response.status_code == 201:
                        res_json = response.json()
                        st.success(
                            f"🎉 **Sale Recorded Successfully!**\n\n"
                            f"• **Sale ID:** {res_json.get('sale_id')}\n"
                            f"• **Product:** {selected_prod_name}\n"
                            f"• **Total Amount Charged:** ${res_json.get('total_amount'):,.2f}"
                        )
                    else:
                        error_msg = response.json().get("error", "Unknown error occurred")
                        st.error(f"❌ Failed to record sale: {error_msg}")
                        
                except Exception as e:
                    st.error(f"❌ Error sending data to API server: {e}")
