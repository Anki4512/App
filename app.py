import streamlit as st
import pandas as pd
import easyocr
import numpy as np
from PIL import Image
from datetime import datetime

# --- 1. SETUP & CONFIGURATION ---
st.set_page_config(page_title="Ticket Master POS", layout="wide")

# Initialize OCR Reader (Cached so it doesn't reload every time)
@st.cache_resource
def load_ocr():
    return easyocr.Reader(['en'])

reader = load_ocr()

# Initialize the "Excel Sheet" in memory if it doesn't exist
if 'data' not in st.session_state:
    st.session_state.data = pd.DataFrame(columns=[
        "Time", "Ticket #", "Type", "Game Price", "Payout Amt", "Net Cash"
    ])

# --- 2. SIDEBAR (CONTROLS) ---
st.sidebar.header("⚙️ Scanner Settings")
default_price = st.sidebar.number_input("Default Ticket Price ($)", value=10.00, step=1.00)
scan_mode = st.sidebar.radio("Mode", ["Sale (Cash In)", "Payout (Cash Out)"])

# --- 3. MAIN INTERFACE ---
st.title("🎟️ Lottery Ticket Scanner & Ledger")

# Top Metrics (The Dashboard)
df = st.session_state.data
total_sales = df["Game Price"].sum()
total_payouts = df["Payout Amt"].sum()
net_balance = df["Net Cash"].sum()

col1, col2, col3 = st.columns(3)
col1.metric("Total Sales (In)", f"${total_sales:,.2f}")
col2.metric("Total Payouts (Out)", f"${total_payouts:,.2f}")
col3.metric("Current Register Cash", f"${net_balance:,.2f}")

st.divider()

# --- 4. SCANNING LOGIC ---
col_cam, col_process = st.columns([1, 2])

with col_cam:
    st.subheader("1. Scan Ticket")
    # Camera Input
    img_file = st.camera_input("Take a picture of the Ticket Edge")

if img_file is not None:
    # Convert image for OCR
    bytes_data = img_file.getvalue()
    image = Image.open(img_file)
    image_np = np.array(image)

    with col_process:
        st.subheader("2. Processing...")
        with st.spinner('Reading ticket number...'):
            # Perform OCR
            results = reader.readtext(image_np, detail=0)
            
            # Simple logic: Take the longest number found (usually the serial)
            # You can improve this with Regex later
            detected_text = max(results, key=len) if results else "UNKNOWN"
            
            st.success(f"Detected Ticket #: **{detected_text}**")
            
            # Form Buttons
            if st.button("✅ Add to Ledger"):
                # Calculate Logic
                if scan_mode == "Sale (Cash In)":
                    price = default_price
                    payout = 0.0
                    net = price
                else:
                    price = 0.0
                    payout = st.number_input("Enter Prize Amount", value=5.00)
                    net = -payout

                # Create new row
                new_row = {
                    "Time": datetime.now().strftime("%H:%M:%S"),
                    "Ticket #": detected_text,
                    "Type": scan_mode,
                    "Game Price": price,
                    "Payout Amt": payout,
                    "Net Cash": net
                }
                
                # Add to dataframe
                st.session_state.data = pd.concat([
                    pd.DataFrame([new_row]), st.session_state.data
                ], ignore_index=True)
                
                st.rerun() # Refresh to show new data

# --- 5. THE "EXCEL" TABLE ---
st.subheader("3. Transaction Ledger")
# Data Editor allows you to edit cells manually if OCR makes a mistake
edited_df = st.data_editor(
    st.session_state.data,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Net Cash": st.column_config.NumberColumn(
            "Net Cash",
            format="$%.2f",
        ),
        "Game Price": st.column_config.NumberColumn(format="$%.2f"),
        "Payout Amt": st.column_config.NumberColumn(format="$%.2f"),
    }
)

# Optional: Sync manual edits back to state
if not edited_df.equals(st.session_state.data):
    st.session_state.data = edited_df
