from pathlib import Path
from datetime import datetime
import uuid

import pandas as pd
import streamlit as st

# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Invoice Processing System",
    page_icon="📄",
    layout="wide"
)

DATA_DIR = Path("data")
UPLOAD_DIR = Path("uploads")
DATA_FILE = DATA_DIR / "invoices.csv"

DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)

COLUMNS = [
    "id", "filename", "uploaded_at", "supplier",
    "invoice_number", "amount", "status", "notes"
]

def load_data():
    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE)
        for column in COLUMNS:
            if column not in df.columns:
                df[column] = ""
        return df[COLUMNS]
    return pd.DataFrame(columns=COLUMNS)

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

def money(value):
    return f"R {float(value):,.2f}"

def add_invoice(filename, supplier, invoice_number, amount, notes):
    df = load_data()

    new_invoice = {
        "id": str(uuid.uuid4())[:8],
        "filename": filename,
        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "supplier": supplier,
        "invoice_number": invoice_number,
        "amount": float(amount),
        "status": "Pending Review",
        "notes": notes
    }

    df = pd.concat([df, pd.DataFrame([new_invoice])], ignore_index=True)
    save_data(df)

# --------------------------------------------------
# PAGE 1: DASHBOARD
# --------------------------------------------------

def dashboard():
    st.title("📊 Invoice Dashboard")
    st.write("Welcome to your Invoice Processing System.")

    df = load_data()

    total = len(df)
    pending = len(df[df["status"] == "Pending Review"])
    approved = len(df[df["status"] == "Approved"])
    rejected = len(df[df["status"] == "Needs Correction"])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Invoices", total)
    col2.metric("Pending Review", pending)
    col3.metric("Approved", approved)
    col4.metric("Needs Correction", rejected)

    st.divider()
    st.subheader("Recent Invoices")

    if df.empty:
        st.info("No invoices have been uploaded yet. Go to Upload Invoices to get started.")
    else:
        st.dataframe(
            df.sort_values("uploaded_at", ascending=False).head(10),
            use_container_width=True,
            hide_index=True
        )

# --------------------------------------------------
# PAGE 2: UPLOAD INVOICES
# --------------------------------------------------

def upload_invoices():
    st.title("📤 Upload Invoices")
    st.write("Upload invoice documents and register their details.")

    uploaded_file = st.file_uploader(
        "Choose an invoice file",
        type=["pdf", "png", "jpg", "jpeg"]
    )

    with st.form("invoice_form"):
        supplier = st.text_input("Supplier name")
        invoice_number = st.text_input("Invoice number")
        amount = st.number_input(
            "Invoice amount (R)",
            min_value=0.0,
            step=100.0
        )
        notes = st.text_area("Additional notes")

        submitted = st.form_submit_button("Upload and Register Invoice")

    if submitted:
        if uploaded_file is None:
            st.error("Please select an invoice file.")
        elif not supplier.strip() or not invoice_number.strip():
            st.error("Please enter the supplier name and invoice number.")
        elif amount <= 0:
            st.error("Please enter an amount greater than zero.")
        else:
            safe_name = Path(uploaded_file.name).name
            stored_name = f"{uuid.uuid4().hex[:8]}_{safe_name}"

            file_path = UPLOAD_DIR / stored_name
            file_path.write_bytes(uploaded_file.getvalue())

            add_invoice(
                stored_name,
                supplier.strip(),
                invoice_number.strip(),
                amount,
                notes.strip()
            )

            st.success("Invoice uploaded and registered successfully!")
            st.info("The invoice has been added to the Review Queue.")

# --------------------------------------------------
# PAGE 3: REVIEW QUEUE
# --------------------------------------------------

def review_queue():
    st.title("🔎 Review Queue")
    st.write("Inspect invoices awaiting review and update their status.")

    df = load_data()
    pending = df[df["status"] == "Pending Review"]

    if pending.empty:
        st.success("There are no invoices waiting for review.")
        return

    st.write(f"**{len(pending)} invoice(s) awaiting review.**")

    selected_id = st.selectbox(
        "Select an invoice",
        pending["id"].tolist(),
        format_func=lambda x: (
            f"{pending.loc[pending['id'] == x, 'supplier'].iloc[0]} "
            f"— {pending.loc[pending['id'] == x, 'invoice_number'].iloc[0]}"
        )
    )

    invoice = df[df["id"] == selected_id].iloc[0]

    st.subheader("Invoice Details")

    col1, col2 = st.columns(2)
    col1.write(f"**Supplier:** {invoice['supplier']}")
    col1.write(f"**Invoice Number:** {invoice['invoice_number']}")
    col2.write(f"**Amount:** {money(invoice['amount'])}")
    col2.write(f"**Uploaded:** {invoice['uploaded_at']}")

    st.write(f"**Notes:** {invoice['notes'] or 'No notes'}")

    stored_file = UPLOAD_DIR / str(invoice["filename"])
    if stored_file.exists():
        with open(stored_file, "rb") as file:
            st.download_button(
                "Download Invoice Document",
                data=file.read(),
                file_name=Path(invoice["filename"]).name
            )

    decision = st.radio(
        "Review decision",
        ["Approved", "Needs Correction"],
        horizontal=True
    )

    review_notes = st.text_area("Review comments")

    if st.button("Save Review Decision", type="primary"):
        df.loc[df["id"] == selected_id, "status"] = decision
        df.loc[df["id"] == selected_id, "notes"] = review_notes
        save_data(df)
        st.success(f"Invoice updated: {decision}")
        st.rerun()

# --------------------------------------------------
# PAGE 4: INVOICE HISTORY
# --------------------------------------------------

def invoice_history():
    st.title("📚 Invoice History")
    st.write("View all invoices registered in the system.")

    df = load_data()

    if df.empty:
        st.info("No invoice history is available yet.")
        return

    status_filter = st.selectbox(
        "Filter by status",
        ["All", "Pending Review", "Approved", "Needs Correction"]
    )

    if status_filter != "All":
        df = df[df["status"] == status_filter]

    st.dataframe(
        df.sort_values("uploaded_at", ascending=False),
        use_container_width=True,
        hide_index=True
    )

    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download Invoice History (CSV)",
        data=csv,
        file_name="invoice_history.csv",
        mime="text/csv"
    )

# --------------------------------------------------
# PAGE 5: REPORTS
# --------------------------------------------------

def reports():
    st.title("📈 Invoice Reports")
    st.write("Analyse invoice volumes, amounts and processing statuses.")

    df = load_data()

    if df.empty:
        st.info("Upload invoices to start generating reports.")
        return

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Invoices by Status")
        status_counts = df["status"].value_counts()
        st.bar_chart(status_counts)

    with col2:
        st.subheader("Invoice Amount by Status")
        amount_by_status = df.groupby("status")["amount"].sum()
        st.bar_chart(amount_by_status)

    st.divider()

    st.subheader("Invoice Summary")
    st.write(f"**Total invoice value:** {money(df['amount'].sum())}")
    st.write(f"**Average invoice value:** {money(df['amount'].mean())}")
    st.write(f"**Number of invoices:** {len(df)}")

# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

pages = [
    st.Page(dashboard, title="Dashboard", icon="📊", default=True),
    st.Page(upload_invoices, title="Upload Invoices", icon="📤"),
    st.Page(review_queue, title="Review Queue", icon="🔎"),
    st.Page(invoice_history, title="Invoice History", icon="📚"),
    st.Page(reports, title="Reports", icon="📈"),
]

navigation = st.navigation(pages)

with st.sidebar:
    st.title("📄 Invoice System")
    st.caption("Invoice Processing Demo")
    st.divider()

navigation.run()
