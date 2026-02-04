import streamlit as st
import pandas as pd
import os
from datetime import datetime
from fpdf import FPDF

# --- CONFIGURATION & SETUP ---
st.set_page_config(page_title="Pilinio Enterprise Management System", layout="wide")

# File paths
FARMERS_FILE = 'farmers_db.csv'
RECEIVING_FILE = 'receiving_logs.csv'
PRODUCTION_FILE = 'production_logs.csv'
SALES_FILE = 'sales_logs.csv'
USERS_FILE = 'users_db.csv'

# --- 1. BACKEND FUNCTIONS ---

def inject_custom_css():
    st.markdown("""
        <style>
        /* GLOBAL: Increase base font size slightly for better readability on mobile */
        html, body, [class*="css"]  {
            font-family: 'Inter', sans-serif;
        }
        
        /* BUTTONS: Make them full width on mobile-sized screens & taller for touch */
        .stButton > button {
            width: 100%;
            padding-top: 0.75rem;
            padding-bottom: 0.75rem;
            font-size: 1.1rem;
            border-radius: 8px;
            font-weight: 600;
        }

        /* INPUTS: Increase height of text inputs, number inputs, select boxes for easier tapping */
        .stTextInput > div > div > input, 
        .stNumberInput > div > div > input,
        .stSelectbox > div > div > div {
            min-height: 50px;
            font-size: 1rem;
        }
        
        /* DATA ENTRY FORMS: Add spacing between rows */
        .stForm > div {
            gap: 1.5rem;
        }
        
        /* DATAFRAMES: Ensure horizontal scroll on mobile */
        .stDataFrame {
            overflow-x: auto;
        }
        
        /* METRICS: Ensure they don't break layout on super small screens */
        [data-testid="stMetric"] {
            background-color: #f8f9fa;
            padding: 10px;
            border-radius: 8px;
            border: 1px solid #e9ecef;
            text-align: center;
        }
        /* Dark mode adjustment for metrics */
        @media (prefers-color-scheme: dark) {
            [data-testid="stMetric"] {
                background-color: #262730;
                border: 1px solid #494b55;
            }
        }
        </style>
    """, unsafe_allow_html=True)

def load_data(file_path, columns):
    if not os.path.exists(file_path):
        df = pd.DataFrame(columns=columns)
        df.to_csv(file_path, index=False)
        return df
    return pd.read_csv(file_path)

def save_data(df, file_path):
    df.to_csv(file_path, index=False)

def create_invoice_pdf(invoice_id, date, buyer, item, qty, price, total):
    """Generates a PDF invoice and returns the bytes."""
    pdf = FPDF()
    pdf.add_page()
    
    # Header
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "Pilinio Federation of High Value Crops Growers Inc.", ln=True, align='C')
    pdf.set_font("Arial", size=10)
    pdf.cell(0, 5, "Zone 1, Hacienda Salamat, Cadlan, Pili, Camarines Sur", ln=True, align='C')
    pdf.ln(10)
    
    # Title
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, "DELIVERY RECEIPT / CHARGE INVOICE", ln=True, align='C')
    pdf.ln(5)
    
    # Details
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 8, f"Invoice #: {invoice_id}", ln=True)
    pdf.cell(0, 8, f"Date: {date}", ln=True)
    pdf.cell(0, 8, f"Customer: {buyer}", ln=True)
    pdf.ln(10)
    
    # Table Header
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(80, 10, "Item", 1)
    pdf.cell(30, 10, "Qty", 1, align='C')
    pdf.cell(40, 10, "Unit Price", 1, align='R')
    pdf.cell(40, 10, "Amount", 1, align='R')
    pdf.ln()
    
    # Table Row
    pdf.set_font("Arial", size=12)
    pdf.cell(80, 10, str(item), 1)
    pdf.cell(30, 10, str(qty), 1, align='C')
    pdf.cell(40, 10, f"{price:,.2f}", 1, align='R')
    pdf.cell(40, 10, f"{total:,.2f}", 1, align='R')
    pdf.ln()
    
    # Footer - Total
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(150, 10, "TOTAL AMOUNT", 1, align='R')
    pdf.cell(40, 10, f"{total:,.2f}", 1, align='R')
    pdf.ln(20)
    
    # Signatures
    pdf.set_font("Arial", size=10)
    pdf.cell(90, 10, "Prepared By:", ln=False)
    pdf.cell(90, 10, "Received By:", ln=True)
    pdf.ln(10)
    pdf.cell(90, 5, f"{st.session_state.get('username', 'System User')}", ln=False)
    pdf.cell(90, 5, "_________________________", ln=True)
    
    return pdf.output(dest='S').encode('latin-1')

# --- 2. AUTHENTICATION ---

def login():
    inject_custom_css()
    st.title("🔐 PEMS Login")
    
    # Ensure users file exists
    if not os.path.exists(USERS_FILE):
        # Create default admin if missing
        default_df = pd.DataFrame({'Username': ['admin'], 'Password': ['admin123'], 'Role': ['Manager']})
        default_df.to_csv(USERS_FILE, index=False)
    
    users = pd.read_csv(USERS_FILE)
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        
        if submitted:
            user_row = users[(users['Username'] == username) & (users['Password'] == password)]
            if not user_row.empty:
                st.session_state['logged_in'] = True
                st.session_state['username'] = username
                st.session_state['role'] = user_row.iloc[0]['Role']
                st.success("Login Successful!")
                st.rerun()
            else:
                st.error("Invalid Username or Password")

def logout():
    st.session_state['logged_in'] = False
    st.session_state['role'] = None
    st.rerun()

# --- 3. MAIN APP WRAPPER ---

def main_app():
    inject_custom_css()
    st.sidebar.title(f"👤 {st.session_state['username']} ({st.session_state['role']})")
    if st.sidebar.button("Logout"):
        logout()
        
    st.sidebar.title("Navigation")
    
    # RBAC: Define Menu Options
    if st.session_state['role'] == "Manager":
         options = ["Dashboard", "Farmer Registry", "Receiving (Module A)", "Processing (Module B)", "Inventory & Sales (Module C)", "Data Logs"]
    else:
        # Staff Logic: Restricted Access
        options = ["Farmer Registry", "Receiving (Module A)", "Processing (Module B)"]
        
    menu = st.sidebar.radio("Go to:", options)

    # --- PAGE: DASHBOARD ---
    if menu == "Dashboard":
        st.subheader("📊 Operations Dashboard")
        st.title("🌱 Pilinio Enterprise Management System (PEMS)")
        
        # Load data
        df_farmers = load_data(FARMERS_FILE, ['Farmer Name', 'Cluster', 'Status'])
        df_receiving = load_data(RECEIVING_FILE, ['Date', 'Farmer', 'Variety', 'Weight_Kg', 'Quality_Status'])
        df_prod = load_data(PRODUCTION_FILE, ['Batch_ID', 'Date', 'Fresh_Input_Kg', 'Dried_Output_Kg', 'Recovery_Rate', 'Status'])
        
        # Metrics
        total_farmers = len(df_farmers)
        total_fresh = df_receiving[df_receiving['Quality_Status'] == 'ACCEPTED']['Weight_Kg'].sum()
        total_dried = df_prod['Dried_Output_Kg'].sum()
        
        # Calculate Average Recovery Rate (Weighted Average)
        avg_recovery = 0
        if not df_prod.empty:
            total_prod_fresh = df_prod['Fresh_Input_Kg'].sum()
            if total_prod_fresh > 0:
                avg_recovery = (total_dried / total_prod_fresh) * 100
    
        # Display Metrics (The "EOMS Data" for PRDP)
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Farmers Registered", f"{total_farmers}")
        col2.metric("Total Fresh Input", f"{total_fresh:,.0f} kg")
        col3.metric("Total Dried Output", f"{total_dried:,.0f} kg")
        col4.metric("Avg. Recovery Rate", f"{avg_recovery:.1f}%", help="Standard is ~17%")
    
        st.divider()
        st.info("💡 **Tip:** Monitor the Recovery Rate closely. If it drops below 15%, check the drying temperature.")
    
    # --- PAGE: FARMER REGISTRY ---
    elif menu == "Farmer Registry":
        st.subheader("🧑‍🌾 Farmer Database")
        df_farmers = load_data(FARMERS_FILE, ['Farmer Name', 'Cluster', 'Status'])
        
        with st.form("add_farmer_form"):
            col1, col2 = st.columns(2)
            new_name = col1.text_input("Farmer Name")
            new_cluster = col2.selectbox("Cluster Location", 
                                       ["Zone 1", "Zone 2", "Zone 3", "Zone 4", "Zone 5", "Zone 6", "Zone 7"])
            submitted = st.form_submit_button("Add Farmer")
            
            if submitted and new_name:
                new_data = pd.DataFrame({'Farmer Name': [new_name], 'Cluster': [new_cluster], 'Status': ['Active']})
                df_farmers = pd.concat([df_farmers, new_data], ignore_index=True)
                st.toast("Logging new farmer data...", icon="⏳")
                save_data(df_farmers, FARMERS_FILE)
                st.success(f"Farmer {new_name} added successfully!")
                st.rerun()
    
        st.dataframe(df_farmers, use_container_width=True)
    
    # --- PAGE: RECEIVING (MODULE A) ---
    elif menu == "Receiving (Module A)":
        st.subheader("⚖️ Receiving & Quality Control")
        df_farmers = load_data(FARMERS_FILE, ['Farmer Name', 'Cluster', 'Status'])
        df_logs = load_data(RECEIVING_FILE, ['Date', 'Farmer', 'Variety', 'Weight_Kg', 'Quality_Status', 'Yellowing_Pct', 'Notes'])
        
        farmer_list = df_farmers['Farmer Name'].tolist()
        if not farmer_list:
            st.warning("Please add farmers first.")
        else:
            with st.form("receiving_form"):
                with st.expander("💡 View Tips", expanded=False):
                    st.caption("Press **Tab** to navigate fields and **Cmd+Enter** (Mac) / **Ctrl+Enter** (Win) to submit.")
                
                # Row 1: Selection
                c1, c2 = st.columns(2)
                selected_farmer = c1.selectbox("Select Farmer", farmer_list)
                variety = c2.selectbox("Taro Variety", ["Tinahig", "Balitaka", "Binting Dalaga", "Kinsol"])
                
                # Row 2: Numerical Input
                c3, c4 = st.columns(2)
                weight = c3.number_input("Weight (Kg)", min_value=0.0, step=0.1)
                
                # --- UI IMPROVEMENT: Intuitive Number Input with Immediate Feedback ---
                yellowing = c4.number_input("Quality Check: % Yellowing/Damage", min_value=0, max_value=100, step=1, help="Max allowed is 10%")
                
                # Immediate Visual Feedback (Traffic Light System)
                if yellowing > 10:
                    c4.error(f"❌ REJECT: Damage is {yellowing}% (Over 10% Limit)")
                else:
                    c4.success(f"✅ PASS: Quality acceptable ({yellowing}%)")
    
                notes = st.text_area("Notes")
                
                if st.form_submit_button("Log Delivery"):
                    if weight <= 0:
                        st.error("⚠️ Weight must be greater than 0.")
                    elif not notes.strip():
                        st.error("⚠️ Notes are required.")
                    else:
                        status = "ACCEPTED"
                        if yellowing > 10:
                            status = "REJECTED"
                        
                        new_log = pd.DataFrame({
                            'Date': [datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
                            'Farmer': [selected_farmer], 'Variety': [variety], 'Weight_Kg': [weight],
                            'Quality_Status': [status], 'Yellowing_Pct': [yellowing], 'Notes': [notes]
                        })
                        df_logs = pd.concat([df_logs, new_log], ignore_index=True)
                        st.toast("Logging receiving data...", icon="⏳")
                        save_data(df_logs, RECEIVING_FILE)
                        if status == "ACCEPTED":
                            st.success("✅ Delivery Logged Successfully")
                        else:
                            st.error("⚠️ Delivery Logged as REJECTED")
    
    # --- PAGE: PROCESSING (MODULE B) ---
    elif menu == "Processing (Module B)":
        st.subheader("🔥 Post-Harvest Processing (Drying)")
        st.markdown("Create a batch production record. Watch the **Critical Control Points (CCP)**.")
        
        df_prod = load_data(PRODUCTION_FILE, ['Batch_ID', 'Date', 'Fresh_Input_Kg', 'Dried_Output_Kg', 'Recovery_Rate', 'Temp_C', 'Moisture_Pct', 'Status'])
        
        # Generate a simple Batch ID based on date
        batch_id_suggestion = f"BATCH-{datetime.now().strftime('%Y%m%d-%H%M')}"
        
        with st.form("production_form"):
            col1, col2 = st.columns(2)
            
            batch_id = col1.text_input("Batch ID", value=batch_id_suggestion)
            process_date = col2.date_input("Processing Date", datetime.now())
            
            st.divider()
            st.markdown("**1. Production Quantities**")
            c1, c2 = st.columns(2)
            fresh_input = c1.number_input("Total Fresh Input (kg)", min_value=0.0, step=1.0, help="Weight of fresh leaves put into dryer")
            dried_output = c2.number_input("Total Dried Output (kg)", min_value=0.0, step=0.1, help="Final weight after drying")
            
            st.divider()
            st.markdown("**2. Critical Control Points (CCP)**")
            c3, c4 = st.columns(2)
            temp_c = c3.number_input("Drying Temperature (°C)", min_value=0, max_value=100, value=60)
            moisture = c4.number_input("Final Moisture Content (%)", min_value=0.0, max_value=20.0, value=10.0)
            
            if st.form_submit_button("Submit Batch Record"):
                # --- LOGIC: Recovery Rate Calculation ---
                recovery_rate = 0
                if fresh_input > 0:
                    recovery_rate = (dried_output / fresh_input) * 100
                
                # --- LOGIC: CCP Validation (EOM Section IV.2) ---
                warnings = []
                status = "PASSED"
                
                # Check Temp (Target: 60-70C)
                if not (60 <= temp_c <= 70):
                    warnings.append(f"⚠️ Temp {temp_c}°C is outside range (60-70°C).")
                    status = "FLAGGED"
                
                # Check Moisture (Target: 10-12%)
                if not (10 <= moisture <= 12):
                    warnings.append(f"⚠️ Moisture {moisture}% is outside range (10-12%).")
                    status = "FLAGGED"
                    
                # Check Recovery Rate (Target ~17%)
                if recovery_rate < 15:
                     warnings.append(f"📉 Low Recovery Rate ({recovery_rate:.1f}%). Check raw material quality.")
                
                # Feedback to User
                if status == "PASSED":
                    st.success(f"✅ Batch {batch_id} Recorded Successfully! Recovery: {recovery_rate:.1f}%")
                else:
                    st.warning(f"⚠️ Batch Recorded with Issues: {', '.join(warnings)}")
                
                # Save Data
                new_prod = pd.DataFrame({
                    'Batch_ID': [batch_id],
                    'Date': [process_date],
                    'Fresh_Input_Kg': [fresh_input],
                    'Dried_Output_Kg': [dried_output],
                    'Recovery_Rate': [recovery_rate],
                    'Temp_C': [temp_c],
                    'Moisture_Pct': [moisture],
                    'Status': [status]
                })
                df_prod = pd.concat([df_prod, new_prod], ignore_index=True)
                st.toast("Logging batch production data...", icon="⏳")
                save_data(df_prod, PRODUCTION_FILE)
    
    # --- PAGE: INVENTORY & SALES (MODULE C) ---
    elif menu == "Inventory & Sales (Module C)":
        st.subheader("📦 Inventory Management & Sales")
        
        # 1. Load Data
        df_prod = load_data(PRODUCTION_FILE, ['Batch_ID', 'Date', 'Dried_Output_Kg'])
        df_sales = load_data(SALES_FILE, ['Invoice_ID', 'Date', 'Buyer_Name', 'Product_Type', 'Quantity', 'Total_Amount', 'Payment_Term'])
        
        # 2. THE LOGIC FLOW (The "Brain")
        
        # Step A: Calculate Total Supply (From Production)
        total_supply_kg = df_prod['Dried_Output_Kg'].sum()
        
        # Step B: Calculate Total Demand (From Sales)
        # We need to convert units to Kg for the inventory subtraction
        total_sold_kg = 0
        total_revenue_php = 0
        
        if not df_sales.empty:
            for index, row in df_sales.iterrows():
                qty = row['Quantity']
                p_type = row['Product_Type']
                
                # Convert to Kg based on product type
                if "Bulk" in p_type:
                    total_sold_kg += (qty * 15)
                elif "Retail" in p_type:
                    total_sold_kg += (qty * 0.114)
                    
            total_revenue_php = df_sales['Total_Amount'].sum()
    
        # Step C: Calculate Current Stock (The Pool Method)
        current_stock_kg = total_supply_kg - total_sold_kg
        
        # --- SECTION 1: THE SCOREBOARD ---
        col1, col2, col3 = st.columns(3)
        col1.metric("📦 Current Stock (Dried)", f"{current_stock_kg:,.2f} kg")
        col2.metric("💰 Total Revenue", f"₱{total_revenue_php:,.2f}")
        col3.metric("🏭 Total Produced", f"{total_supply_kg:,.2f} kg")
        
        st.divider()
        
        # --- SECTION 2: THE SALES FORM ---
        st.markdown("### 🛒 Log New Sale")
        
        with st.form("sales_form"):
            with st.expander("💡 View Tips", expanded=False):
                st.caption("System will auto-calculate price and check inventory levels.")
            
            c1, c2 = st.columns(2)
            
            # Inputs
            buyer_name = c1.selectbox("Buyer Name", ["Deloverges", "RPM Pili Nuts", "KADIWA", "Walk-in Client", "Other"])
            product_type = c2.selectbox("Product Type", ["Dried Leaves (Bulk - 15kg)", "Dried Leaves (Retail - 114g)"])
            
            c3, c4 = st.columns(2)
            quantity = c3.number_input("Quantity (Units)", min_value=1, step=1)
            payment_term = c4.selectbox("Payment Term", ["COD (Cash on Delivery)", "Consignment"])
            
            # Auto-Price Logic (Visual only, actual calc happens on submit to be safe)
            unit_price = 3150 if "Bulk" in product_type else 50
            estimated_total = quantity * unit_price
            c3.caption(f"Unit Price: ₱{unit_price:,.0f}")
            c4.caption(f"**Total Amount: ₱{estimated_total:,.2f}**")
    
            submitted = st.form_submit_button("Confirm Sale")

        if submitted:
            # --- STEP D: THE GUARDRAIL (Validation) ---
            
            # 1. Calculate Proposed Sale in Kg
            proposed_sale_kg = 0
            if "Bulk" in product_type:
                proposed_sale_kg = quantity * 15
            else:
                proposed_sale_kg = quantity * 0.114
            
            # 2. Check against Current Stock
            if proposed_sale_kg > current_stock_kg:
                st.error(f"⛔ INSUFFICIENT STOCK! You are trying to sell {proposed_sale_kg:.2f} kg, but only have {current_stock_kg:.2f} kg available.")
            else:
                # 3. Log the Sale if Valid
                invoice_id = f"INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                
                new_sale = pd.DataFrame({
                    'Invoice_ID': [invoice_id],
                    'Date': [datetime.now().strftime("%Y-%m-%d")],
                    'Buyer_Name': [buyer_name],
                    'Product_Type': [product_type],
                    'Quantity': [quantity],
                    'Total_Amount': [estimated_total],
                    'Payment_Term': [payment_term]
                })
                
                df_sales = pd.concat([df_sales, new_sale], ignore_index=True)
                st.toast("Processing sales transaction...", icon="💰")
                save_data(df_sales, SALES_FILE)
                
                # Store PDF Data in Session State so it persists after simple interaction (if we don't rerun)
                # Or generate immediately and show button
                
                pdf_bytes = create_invoice_pdf(invoice_id, datetime.now().strftime("%Y-%m-%d"), 
                                             buyer_name, product_type, quantity, unit_price, estimated_total)
                
                st.success(f"✅ Sale Confirmed! Invoice: {invoice_id}")
                st.download_button(label="📄 Download Invoice PDF", 
                                   data=pdf_bytes, 
                                   file_name=f"{invoice_id}.pdf", 
                                   mime="application/pdf")
                
                # Note: We are NOT calling st.rerun() here so the user has time to click download.
                # The form will reset only on the next interaction.
    
    # --- PAGE: DATA LOGS ---
    elif menu == "Data Logs":
        st.subheader("📂 Operations Data Logs")
        
        # Adjust tabs based on Role logic, or just show relevant ones?
        # If staff, they shouldn't see Sales Logs ideally if they can't access Module C.
        # But for simplicity, we follow the "Hide Module C Page" rule. 
        # If we want to be strict, we hide Sales tab for staff.
        
        tabs = ["Receiving Logs", "Production Logs"]
        if st.session_state['role'] == "Manager":
             tabs.append("Sales Logs")
             
        active_tabs = st.tabs(tabs)
        
        with active_tabs[0]:
            df_logs = load_data(RECEIVING_FILE, ['Date', 'Farmer', 'Variety', 'Weight_Kg', 'Quality_Status'])
            st.dataframe(df_logs, use_container_width=True)
        
        with active_tabs[1]:
            df_prod = load_data(PRODUCTION_FILE, ['Batch_ID', 'Date', 'Fresh_Input_Kg', 'Dried_Output_Kg', 'Recovery_Rate', 'Status'])
            st.dataframe(df_prod, use_container_width=True)
    
        if len(tabs) > 2:
            with active_tabs[2]:
                 df_sales = load_data(SALES_FILE, ['Invoice_ID', 'Date', 'Buyer_Name', 'Product_Type', 'Quantity', 'Total_Amount', 'Payment_Term'])
                 st.dataframe(df_sales, use_container_width=True)

# --- APP ENTRY POINT ---

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'role' not in st.session_state:
    st.session_state['role'] = None

if not st.session_state['logged_in']:
    login()
else:
    main_app()
