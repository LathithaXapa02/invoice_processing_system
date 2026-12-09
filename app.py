<<<<<<< Updated upstream
=======
import streamlit as st
from pathlib import Path
>>>>>>> Stashed changes
from datetime import datetime
from html import escape
import json
import logging
import os
from pathlib import Path
import uuid
import tempfile

import pandas as pd
<<<<<<< Updated upstream
import streamlit as st
from dotenv import load_dotenv
=======

from ocr_utils import extract_text_from_invoice
from ai_extractor import extract_invoice_fields
>>>>>>> Stashed changes

from invoice_processing.database import InvoiceRepository
from invoice_processing.models import available_models, load_models
from invoice_processing.ocr import InvoiceOCR, OCRProcessingError
from invoice_processing.openrouter import ExtractionError, OpenRouterClient
from invoice_processing.processor import extraction_from_json, process_invoice
from invoice_processing.schema import InvoiceExtraction
from invoice_processing.storage import DocumentStorage, UploadValidationError

st.set_page_config(
    page_title="Invoice Processing System",
    page_icon="📄",
    layout="wide",
)

LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")


<<<<<<< Updated upstream
def configured_path(variable: str, default: str) -> Path:
    value = Path(os.getenv(variable, default)).expanduser()
    return value if value.is_absolute() else PROJECT_ROOT / value


def configured_positive_int(variable: str, default: int) -> int:
    try:
        value = int(os.getenv(variable, str(default)))
    except ValueError as exc:
        raise ValueError(f"{variable} must be a positive integer.") from exc
    if value <= 0:
        raise ValueError(f"{variable} must be a positive integer.")
    return value
=======

COLUMNS = [
    "id",
    "filename",
    "uploaded_at",
    "supplier",
    "invoice_number",
    "invoice_date",
    "currency",
    "subtotal",
    "tax_amount",
    "total_amount",
    "amount",
    "status",
    "notes"
]

def load_data():
    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE)

        for column in COLUMNS:
            if column not in df.columns:
                df[column] = ""

        # Ensure text columns can store text and comments
        text_columns = [
            "id",
            "filename",
            "uploaded_at",
            "supplier",
            "invoice_number",
            "invoice_date",
            "currency",
            "status",
            "notes"
        ]

        for column in text_columns:
            df[column] = df[column].fillna("").astype(str)

        return df[COLUMNS]

    return pd.DataFrame(columns=COLUMNS)
def save_data(df):
    df.to_csv(DATA_FILE, index=False)
>>>>>>> Stashed changes


DATA_DIR = PROJECT_ROOT / "data"
LEGACY_DATA_FILE = DATA_DIR / "invoices.csv"
DATABASE_PATH = configured_path("INVOICE_DB_PATH", "data/invoices.sqlite3")
UPLOAD_DIR = configured_path("INVOICE_STORAGE_DIR", "uploads")
MAX_UPLOAD_BYTES = configured_positive_int("MAX_UPLOAD_MB", 20) * 1024 * 1024
MAX_PDF_PAGES = configured_positive_int("MAX_PDF_PAGES", 50)
PADDLEOCR_LANG = os.getenv("PADDLEOCR_LANG", "en")

DATA_DIR.mkdir(parents=True, exist_ok=True)
REPOSITORY = InvoiceRepository(DATABASE_PATH, LEGACY_DATA_FILE)
DOCUMENT_STORAGE = DocumentStorage(
    UPLOAD_DIR,
    max_size_bytes=MAX_UPLOAD_BYTES,
    max_pdf_pages=MAX_PDF_PAGES,
)


def apply_app_styles():
    st.markdown(
        """
        <style>
        :root {
            --ink: #20233a;
            --muted: #7d8297;
            --line: #e9eaf1;
            --violet: #7251e8;
            --violet-dark: #5235c5;
            --lime: #d7f45b;
        }

<<<<<<< Updated upstream
        html, body, [class*="css"] {
            font-family: "Segoe UI", "Helvetica Neue", sans-serif;
        }
        [data-testid="stAppViewContainer"] {
            background: #f6f7fb;
            color: var(--ink);
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        [data-testid="stMain"] .block-container {
            max-width: 1440px;
            padding: 2rem 3rem 3.5rem;
        }
        [data-testid="stSidebar"] {
            background: #171728;
            border-right: 1px solid #25253a;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
            color: #b7b9ca;
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
            color: #ffffff;
            font-size: 1rem;
            letter-spacing: -0.02em;
        }
        [data-testid="stSidebar"] [data-testid="stSidebarNav"] {
            padding-top: 1rem;
        }
        [data-testid="stSidebar"] nav[aria-label="App pages"] a {
            border-radius: 10px;
            color: #ffffff;
            font-size: 0.95rem;
            font-weight: 600;
            margin: 0.15rem 0.7rem;
            transition: background 150ms ease, color 150ms ease;
        }
        [data-testid="stSidebar"] nav[aria-label="App pages"] a p {
            color: #ffffff;
            font-size: 0.95rem;
            font-weight: 600;
        }
        [data-testid="stSidebar"] nav[aria-label="App pages"] a span {
            color: #ffffff;
        }
        [data-testid="stSidebar"] nav[aria-label="App pages"] a:hover {
            background: #25253b;
            color: #ffffff;
        }
        [data-testid="stSidebar"] nav[aria-label="App pages"] a[aria-current="page"] {
            background: #30284f;
            color: #ffffff;
        }
        [data-testid="stSidebar"] nav[aria-label="App pages"] a[aria-current="page"] p,
        [data-testid="stSidebar"] nav[aria-label="App pages"] a[aria-current="page"] span {
            color: #ffffff;
        }
        [data-testid="stSidebar"] hr {
            border-color: #303047;
        }
        h1, h2, h3, h4 {
            color: var(--ink);
            letter-spacing: -0.035em;
        }
        [data-testid="stMarkdownContainer"] p {
            color: #62677c;
        }
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stSelectbox"] [role="combobox"] {
            background: #ffffff;
            border-color: #dfe1eb;
            border-radius: 10px;
        }
        [data-testid="stFileUploader"] section {
            background: #fbfaff;
            border: 1px dashed #c9c0f1;
            border-radius: 14px;
        }
        .stButton > button,
        [data-testid="stFormSubmitButton"] button,
        [data-testid="stDownloadButton"] button {
            background: var(--violet);
            border: 1px solid var(--violet);
            border-radius: 10px;
            color: #ffffff;
            font-weight: 600;
            min-height: 2.7rem;
            transition: background 150ms ease, transform 150ms ease;
        }
        .stButton > button:hover,
        [data-testid="stFormSubmitButton"] button:hover,
        [data-testid="stDownloadButton"] button:hover {
            background: var(--violet-dark);
            border-color: var(--violet-dark);
            color: #ffffff;
            transform: translateY(-1px);
        }
        [data-testid="stDataFrame"] {
            border: 1px solid var(--line);
            border-radius: 14px;
            overflow: hidden;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 16px;
        }
        [data-testid="stMetric"] {
            background: transparent;
        }
        .brand-lockup {
            align-items: center;
            display: flex;
            gap: 0.7rem;
            padding: 0.65rem 0 0.4rem;
        }
        .brand-mark {
            align-items: center;
            background: linear-gradient(145deg, #8b6aff, #6544d5);
            border-radius: 11px;
            box-shadow: 0 5px 16px #6849da55;
            color: #ffffff;
            display: inline-flex;
            font-size: 1rem;
            font-weight: 800;
            height: 2.25rem;
            justify-content: center;
            width: 2.25rem;
        }
        .brand-name {
            color: #ffffff;
            font-size: 0.98rem;
            font-weight: 700;
            letter-spacing: -0.025em;
        }
        .brand-caption {
            color: #8d90a6;
            font-size: 0.76rem;
            margin: 0.45rem 0 0;
        }
        .page-heading {
            margin: 0.15rem 0 1.65rem;
        }
        .page-eyebrow {
            color: var(--violet);
            font-size: 0.72rem;
            font-weight: 750;
            letter-spacing: 0.13em;
            margin-bottom: 0.42rem;
            text-transform: uppercase;
        }
        .page-title {
            color: var(--ink);
            font-size: clamp(1.75rem, 3vw, 2.35rem);
            font-weight: 750;
            letter-spacing: -0.055em;
            line-height: 1.15;
            margin: 0;
        }
        .page-description {
            color: var(--muted);
            font-size: 0.98rem;
            margin-top: 0.48rem;
        }
        .welcome-panel {
            align-items: center;
            background: linear-gradient(112deg, #6746d9 0%, #845de9 62%, #9a76f1 100%);
            border-radius: 18px;
            box-shadow: 0 12px 30px #6849da20;
            box-sizing: border-box;
            color: #ffffff;
            display: flex;
            gap: 1.5rem;
            justify-content: space-between;
            margin: 0.3rem 0 1.35rem;
            min-height: 140px;
            overflow: hidden;
            padding: 2rem 2.2rem;
            position: relative;
            width: 100%;
        }
        .welcome-panel:after {
            background: var(--lime);
            border-radius: 50%;
            content: "";
            height: 170px;
            opacity: 0.16;
            position: absolute;
            right: 7%;
            top: -90px;
            width: 170px;
        }
        .welcome-copy, .welcome-meta {
            position: relative;
            z-index: 1;
        }
        .welcome-copy {
            flex: 1 1 auto;
            min-width: 0;
        }
        .welcome-kicker {
            color: #e1d9ff;
            font-size: 0.78rem;
            font-weight: 650;
            letter-spacing: 0.1em;
            text-transform: uppercase;
        }
        .welcome-title {
            color: #ffffff;
            font-size: clamp(1.4rem, 2vw, 1.8rem);
            font-weight: 700;
            letter-spacing: -0.035em;
            overflow-wrap: anywhere;
            margin-top: 0.34rem;
        }
        .welcome-description {
            color: #eee9ff;
            font-size: 0.9rem;
            line-height: 1.45;
            margin-top: 0.3rem;
        }
        .welcome-meta {
            background: #ffffff1b;
            border: 1px solid #ffffff30;
            border-radius: 14px;
            box-sizing: border-box;
            flex: 0 0 auto;
            max-width: 230px;
            min-width: 150px;
            padding: 1rem 1.15rem;
        }
        .welcome-meta-label {
            color: #e6dfff;
            font-size: 0.7rem;
        }
        .welcome-meta-value {
            color: #ffffff;
            font-size: 1.8rem;
            font-weight: 750;
            line-height: 1.2;
            margin-top: 0.2rem;
        }
        .metric-card {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 15px;
            box-sizing: border-box;
            box-shadow: 0 4px 14px #20233a08;
            min-height: 122px;
            overflow-wrap: anywhere;
            padding: 1rem 1.05rem 0.9rem;
        }
        .metric-topline {
            align-items: center;
            display: flex;
            justify-content: space-between;
        }
        .metric-icon {
            align-items: center;
            background: #f1edff;
            border-radius: 10px;
            color: var(--violet);
            display: inline-flex;
            font-size: 0.95rem;
            font-weight: 750;
            height: 2rem;
            justify-content: center;
            width: 2rem;
        }
        .metric-icon.lime {
            background: #f5fadf;
            color: #70841d;
        }
        .metric-icon.blue {
            background: #eaf3ff;
            color: #3974c6;
        }
        .metric-icon.rose {
            background: #fff0f2;
            color: #d2526a;
        }
        .metric-label {
            color: var(--muted);
            font-size: 0.72rem;
            font-weight: 600;
            line-height: 1.35;
            margin-top: 0.65rem;
        }
        .metric-value {
            color: var(--ink);
            font-size: 1.85rem;
            font-weight: 750;
            letter-spacing: -0.045em;
            line-height: 1.15;
            margin-top: 0.15rem;
        }
        .section-heading {
            color: var(--ink);
            font-size: 1.08rem;
            font-weight: 700;
            letter-spacing: -0.025em;
            margin: 0.2rem 0 0.85rem;
        }
        .subtle-copy {
            color: var(--muted);
            font-size: 0.86rem;
        }
        .empty-state {
            background: #ffffff;
            border: 1px dashed #d9dbe6;
            border-radius: 15px;
            color: var(--muted);
            padding: 1.4rem;
        }
        .detail-label {
            color: var(--muted);
            font-size: 0.75rem;
            font-weight: 650;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }
        .detail-value {
            color: var(--ink);
            font-size: 1rem;
            font-weight: 650;
            margin: 0.18rem 0 0.9rem;
            overflow-wrap: anywhere;
        }
        .amount-highlight {
            color: var(--violet-dark);
            font-size: 1.65rem;
            font-weight: 750;
            letter-spacing: -0.04em;
        }
        @media (max-width: 760px) {
            [data-testid="stMain"] .block-container {
                padding: 1.3rem 1rem 2rem;
            }
            .welcome-panel {
                align-items: flex-start;
                flex-direction: column;
                gap: 1rem;
                padding: 1.5rem;
            }
            .welcome-meta {
                flex-basis: auto;
                min-width: 0;
                width: 100%;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.html(
        """
        <style>
        .st-key-process_invoice_button button,
        .st-key-download_original_invoice_button button,
        .st-key-download_raw_ocr_audit_button button,
        .st-key-download_invoice_history_csv_button button,
        .st-key-save_verified_invoice_button button {
            background: #add8e6;
            border-color: #add8e6;
            color: #000000;
        }
        .st-key-process_invoice_button button:hover,
        .st-key-download_original_invoice_button button:hover,
        .st-key-download_raw_ocr_audit_button button:hover,
        .st-key-download_invoice_history_csv_button button:hover,
        .st-key-save_verified_invoice_button button:hover {
            background: #9acfe0;
            border-color: #9acfe0;
            color: #000000;
        }
        </style>
        """
    )


@st.cache_resource
def get_ocr_service():
    return InvoiceOCR(language=PADDLEOCR_LANG)


def safe_invoice_value(value):
    if value is None or pd.isna(value) or not str(value).strip():
        return None
    return str(value).strip()


def parse_optional_amount(value: str):
    if not value.strip():
        return None
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError("Enter a valid number or leave this amount blank.") from exc


def pending_review_reasons(record):
    try:
        reasons = json.loads(record.get("review_reason") or "[]")
    except json.JSONDecodeError:
        reasons = []
    if record.get("processing_error"):
        reasons.append(record["processing_error"])
    return list(dict.fromkeys(str(reason) for reason in reasons))


def page_header(title, description):
    st.markdown(
        f"""
        <div class="page-heading">
            <div class="page-eyebrow">Invoice workspace</div>
            <h1 class="page-title">{escape(title)}</h1>
            <div class="page-description">{escape(description)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label, value, icon, tone="violet"):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-topline">
                <span class="metric-icon {tone}">{escape(icon)}</span>
            </div>
            <div class="metric-label">{escape(label)}</div>
            <div class="metric-value">{escape(str(value))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_heading(title, detail=None):
    st.markdown(
        f'<div class="section-heading">{escape(title)}</div>',
        unsafe_allow_html=True,
    )
    if detail:
        st.markdown(
            f'<div class="subtle-copy">{escape(detail)}</div>',
            unsafe_allow_html=True,
        )


def invoice_table(df):
    display_df = df[
        ["uploaded_at", "supplier", "invoice_number", "amount", "status"]
    ].rename(
        columns={
            "uploaded_at": "Date added",
            "supplier": "Supplier",
            "invoice_number": "Invoice number",
            "amount": "Amount",
            "status": "Status",
        }
    )
    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Amount": st.column_config.NumberColumn(format="R %.2f"),
        },
    )


def dashboard():
    page_header(
        "Invoice Dashboard",
        "A clear view of extraction activity and what needs attention.",
    )
    df = REPOSITORY.list_invoices()

    total = len(df)
    pending = int((df["status"] == "Pending Review").sum())
    approved = int((df["status"] == "Approved").sum())
    extracted = int((df["extraction_json"] != "{}").sum()) if total else 0
    confidence = (
        pd.to_numeric(df["ocr_confidence"], errors="coerce").dropna()
        if total
        else pd.Series(dtype=float)
    )
    average_confidence = (
        f"{confidence.mean() * 100:.0f}%" if not confidence.empty else "—"
    )

    with st.container():
        st.markdown(
            f"""
            <div class="welcome-panel">
                <div class="welcome-copy">
                    <div class="welcome-kicker">Your finance workspace</div>
                    <div class="welcome-title">From document to verified data.</div>
                    <div class="welcome-description">OCR and AI extraction, with every result ready for human review.</div>
                </div>
                <div class="welcome-meta">
                    <div class="welcome-meta-label">Average OCR confidence</div>
                    <div class="welcome-meta-value">{escape(average_confidence)}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with st.container():
        metric_columns = st.columns(4)
        metrics = [
            ("Total invoices", total, "▤", "violet"),
            ("Awaiting verification", pending, "◷", "lime"),
            ("Extracted", extracted, "✓", "blue"),
            ("Approved", approved, "!", "rose"),
        ]
        for column, (label, value, icon, tone) in zip(metric_columns, metrics):
            with column:
                metric_card(label, value, icon, tone)

    st.space("medium")
    recent_column, status_column = st.columns([1.55, 1], gap="large")
    with recent_column:
        section_heading("Recent invoices", "Latest extraction and review activity")
        if df.empty:
            st.markdown(
                '<div class="empty-state">No invoices yet. Upload your first invoice to start tracking activity.</div>',
                unsafe_allow_html=True,
            )
        else:
            invoice_table(
                df.sort_values("uploaded_at", ascending=False).head(8)
            )

    with status_column:
        section_heading("Status overview", "Invoices by processing stage")
        status_counts = (
            df["status"]
            .value_counts()
            .reindex(
                [
                    "Processing",
                    "Pending Review",
                    "Approved",
                    "Needs Correction",
                    "Rejected",
                ],
                fill_value=0,
            )
        )
        st.bar_chart(status_counts, color="#7251e8")


def upload_invoices():
    page_header(
        "Upload Invoices",
        "Upload a PDF or image to extract invoice details automatically.",
    )

    file_column, details_column = st.columns([0.9, 1.1], gap="large")
    with file_column:
        with st.container(border=True):
            section_heading("Invoice document")
            st.markdown(
                f'<div class="subtle-copy">PDF, PNG or JPG. Up to {MAX_UPLOAD_BYTES // (1024 * 1024)} MB and {MAX_PDF_PAGES} PDF pages.</div>',
                unsafe_allow_html=True,
            )
            uploaded_file = st.file_uploader(
                "Choose an invoice file",
                type=["pdf", "png", "jpg", "jpeg"],
                label_visibility="collapsed",
                max_upload_size=MAX_UPLOAD_BYTES // (1024 * 1024),
            )
            if uploaded_file is None:
                st.caption("Documents are stored under a generated private filename.")
            else:
                st.success(f"Ready to upload: {Path(uploaded_file.name).name}")

    with details_column:
        with st.container(border=True):
            section_heading("Extraction settings")
            configured_models = load_models()
            models = available_models()
            if not models:
                st.error("No AI models are enabled. Check config/models.json.")
                return
            unavailable = [
                f"{model.name}: {model.note}"
                for model in configured_models
                if not model.enabled and model.note
            ]
            for note in unavailable:
                st.caption(note)
            selected_model = st.selectbox(
                "AI model",
                models,
                format_func=lambda model: model.name,
            )
            if selected_model.model_id is None:
                st.error("The selected model has no configured OpenRouter model ID.")
                return
            st.caption(
                "Each extraction is saved for verification. Missing or unreadable "
                "values are kept blank and flagged for review."
            )
            with st.form("invoice_form"):
                submitted = st.form_submit_button(
                    "Process Invoice",
                    key="process_invoice_button",
                    width="stretch",
                )

    if submitted:
        if uploaded_file is None:
            st.error("Please select an invoice file.")
        else:
            try:
                stored_name, page_count = DOCUMENT_STORAGE.save(
                    uploaded_file.getvalue(),
                    uploaded_file.name,
                )
            except UploadValidationError as exc:
                st.error(str(exc))
                return

            invoice_id = uuid.uuid4().hex
            REPOSITORY.create_invoice(
                invoice_id,
                stored_name,
                datetime.now().isoformat(timespec="seconds"),
                page_count,
            )
            try:
                with st.spinner("Reading invoice and extracting its fields..."):
                    extraction, ocr_result = process_invoice(
                        invoice_id=invoice_id,
                        stored_path=DOCUMENT_STORAGE.path_for(stored_name),
                        model_id=selected_model.model_id,
                        repository=REPOSITORY,
                        ocr_service=get_ocr_service(),
                        openrouter_client=OpenRouterClient(),
                    )
            except (OCRProcessingError, ExtractionError) as exc:
                LOGGER.info("Invoice %s requires manual review: %s", invoice_id, exc)
                st.warning(
                    f"Invoice saved to the Review Queue. Automatic processing "
                    f"needs attention: {exc}"
                )
                st.caption(f"Reference: {invoice_id}")
                return

            st.success("Invoice processed and added to the Review Queue.")
            st.caption(
                f"Reference: {invoice_id} · {len(ocr_result.pages)} page(s) · "
                f"Model: {selected_model.name}"
            )
            missing = [
                field
                for field, value in extraction.model_dump().items()
                if value is None
            ]
            if missing:
                st.warning(
                    "Some values were not readable and need verification: "
                    + ", ".join(missing)
                )
            st.json(extraction.model_dump(mode="json"))

=======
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
    st.write("Upload an invoice and extract its details using AI.")

    uploaded_file = st.file_uploader(
        "Choose an invoice file",
        type=["pdf", "png", "jpg", "jpeg"]
    )

    if uploaded_file is None:
        return

    import hashlib

    file_bytes = uploaded_file.getvalue()
    file_signature = hashlib.sha256(file_bytes).hexdigest()

    if st.session_state.get("file_signature") != file_signature:
        st.session_state["file_signature"] = file_signature
        st.session_state.pop("invoice_data", None)

    if st.button("Extract Invoice Details with AI"):
        try:
            with st.spinner("Reading invoice and extracting details..."):
                safe_name = Path(uploaded_file.name).name
                temp_name = f"temp_{uuid.uuid4().hex}_{safe_name}"
                temp_path = UPLOAD_DIR / temp_name

                try:
                    temp_path.write_bytes(file_bytes)
                    invoice_text = extract_text_from_invoice(temp_path)
                finally:
                    temp_path.unlink(missing_ok=True)

                if not invoice_text or not invoice_text.strip():
                    st.error("No text could be extracted from this invoice.")
                    return

                invoice_data = extract_invoice_fields(invoice_text)
                st.session_state["invoice_data"] = invoice_data

            st.success("Invoice details extracted successfully!")

        except Exception as error:
            st.error(f"Invoice extraction failed: {error}")
            return

    invoice_data = st.session_state.get("invoice_data")

    if invoice_data is None:
        st.info("Click the button above to extract invoice details.")
        return

    st.subheader("Review Extracted Invoice Details")
    st.write("Check the information and correct any mistakes before saving.")

    with st.form("invoice_form"):
        supplier = st.text_input(
            "Supplier name",
            value=str(invoice_data.get("supplier_name") or "")
        )

        invoice_number = st.text_input(
            "Invoice number",
            value=str(invoice_data.get("invoice_number") or "")
        )

        invoice_date = st.text_input(
            "Invoice date",
            value=str(invoice_data.get("invoice_date") or "")
        )

        currency = st.text_input(
            "Currency",
            value=str(invoice_data.get("currency") or "")
        )

        subtotal = st.number_input(
            "Subtotal",
            min_value=0.0,
            value=float(invoice_data.get("subtotal") or 0),
            step=100.0
        )

        tax_amount = st.number_input(
            "VAT / Tax amount",
            min_value=0.0,
            value=float(invoice_data.get("tax_amount") or 0),
            step=100.0
        )

        total_amount = st.number_input(
            "Total amount",
            min_value=0.0,
            value=float(invoice_data.get("total_amount") or 0),
            step=100.0
        )

        notes = st.text_area("Additional notes")

        submitted = st.form_submit_button("Save Invoice for Review")

    if submitted:
        if not supplier.strip() or not invoice_number.strip():
            st.error("Supplier name and invoice number are required.")

        elif not invoice_date.strip() or not currency.strip():
            st.error("Invoice date and currency are required.")

        elif subtotal <= 0 or total_amount <= 0:
            st.error("Subtotal and total amount must be greater than zero.")

        else:
            corrected_data = {
                "supplier_name": supplier.strip(),
                "invoice_number": invoice_number.strip(),
                "invoice_date": invoice_date.strip(),
                "currency": currency.strip().upper(),
                "subtotal": subtotal,
                "tax_amount": tax_amount,
                "total_amount": total_amount
            }

            safe_name = Path(uploaded_file.name).name
            stored_name = f"{uuid.uuid4().hex[:8]}_{safe_name}"
            file_path = UPLOAD_DIR / stored_name
            file_path.write_bytes(file_bytes)

            add_invoice(stored_name, corrected_data, notes.strip())

            st.session_state.pop("invoice_data", None)
            st.session_state.pop("file_signature", None)

            st.success("Invoice saved successfully!")
            st.info("The invoice has been added to the Review Queue.")

def add_invoice(filename, invoice_data, notes):
    df = load_data()

    new_invoice = {
        "id": str(uuid.uuid4())[:8],
        "filename": filename,
        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "supplier": invoice_data.get("supplier_name") or "",
        "invoice_number": invoice_data.get("invoice_number") or "",
        "invoice_date": invoice_data.get("invoice_date") or "",
        "currency": invoice_data.get("currency") or "",
        "subtotal": invoice_data.get("subtotal"),
        "tax_amount": invoice_data.get("tax_amount"),
        "total_amount": invoice_data.get("total_amount"),
        "amount": invoice_data.get("total_amount") or 0,
        "status": "Pending Review",
        "notes": notes
    }

    df = pd.concat(
        [df, pd.DataFrame([new_invoice])],
        ignore_index=True
    )

    save_data(df)

# --------------------------------------------------
# PAGE 3: REVIEW QUEUE
# --------------------------------------------------
>>>>>>> Stashed changes

def review_queue():
    page_header(
        "Review Queue",
        "Verify extracted values against the original invoice before approval.",
    )
    df = REPOSITORY.list_invoices(status="Pending Review")
    pending = df[df["status"] == "Pending Review"]

    if pending.empty:
        st.markdown(
            '<div class="empty-state">There are no invoices waiting for review. New uploads will appear here.</div>',
            unsafe_allow_html=True,
        )
        return

    st.markdown(
        f'<div class="subtle-copy" style="margin-bottom: 1rem;">{len(pending)} invoice(s) need human verification.</div>',
        unsafe_allow_html=True,
    )
    selected_id = st.selectbox(
        "Select an invoice",
        pending["id"].tolist(),
        format_func=lambda invoice_id: (
            f"{safe_invoice_value(pending.loc[pending['id'] == invoice_id, 'supplier'].iloc[0]) or 'Supplier not identified'} "
            f"— {safe_invoice_value(pending.loc[pending['id'] == invoice_id, 'invoice_number'].iloc[0]) or 'Invoice number missing'}"
        ),
    )
    record = REPOSITORY.get_invoice(selected_id)
    if record is None:
        st.error("The selected invoice could not be found.")
        return
    original_extraction = extraction_from_json(record["extraction_json"])
    reasons = pending_review_reasons(record)
    if reasons:
        st.warning("Review flags: " + " · ".join(reasons))

    details_column, decision_column = st.columns([1.05, 0.95], gap="large")
    with details_column:
        with st.container(border=True):
            section_heading("Extracted invoice details")
            confidence = record["ocr_confidence"]
            confidence_text = (
                f"{float(confidence) * 100:.0f}%"
                if confidence is not None
                else "Not available"
            )
            st.caption(
                f"Uploaded {record['uploaded_at']} · {record['page_count']} page(s) · "
                f"OCR confidence: {confidence_text}"
            )
            try:
                file_path = DOCUMENT_STORAGE.path_for(record["filename"])
            except (ValueError, FileNotFoundError) as exc:
                st.error(f"Invoice document unavailable: {exc}")
            else:
                st.download_button(
                    "Download original invoice",
                    data=file_path.read_bytes(),
                    file_name=Path(record["filename"]).name,
                    key="download_original_invoice_button",
                    width="stretch",
                )

            with st.form("review_invoice_form"):
                supplier_name = st.text_input(
                    "Supplier name",
                    value=original_extraction.supplier_name or "",
                )
                supplier_contact = st.text_input(
                    "Supplier contact",
                    value=original_extraction.supplier_contact or "",
                )
                invoice_number = st.text_input(
                    "Invoice number",
                    value=original_extraction.invoice_number or "",
                )
                invoice_date = st.text_input(
                    "Invoice date (YYYY-MM-DD)",
                    value=original_extraction.invoice_date or "",
                )
                currency = st.text_input(
                    "Currency",
                    value=original_extraction.currency or "",
                )
                amount_columns = st.columns(3)
                with amount_columns[0]:
                    subtotal = st.text_input(
                        "Subtotal",
                        value=(
                            str(original_extraction.subtotal)
                            if original_extraction.subtotal is not None
                            else ""
                        ),
                    )
                with amount_columns[1]:
                    vat_amount = st.text_input(
                        "VAT / tax",
                        value=(
                            str(original_extraction.vat_amount)
                            if original_extraction.vat_amount is not None
                            else ""
                        ),
                    )
                with amount_columns[2]:
                    total_amount = st.text_input(
                        "Total amount",
                        value=(
                            str(original_extraction.total_amount)
                            if original_extraction.total_amount is not None
                            else ""
                        ),
                    )
                decision = st.radio(
                    "Review decision",
                    ["Approved", "Needs Correction", "Rejected"],
                    horizontal=True,
                )
                review_notes = st.text_area(
                    "Review comments",
                    value=record["notes"] or "",
                    placeholder="Add a note for the invoice history...",
                    height=100,
                )
                submitted = st.form_submit_button(
                    "Save verified invoice",
                    type="primary",
                    key="save_verified_invoice_button",
                    width="stretch",
                )

            if submitted:
                try:
                    verified = InvoiceExtraction.model_validate(
                        {
                            "supplier_name": safe_invoice_value(supplier_name),
                            "supplier_contact": safe_invoice_value(supplier_contact),
                            "invoice_number": safe_invoice_value(invoice_number),
                            "invoice_date": safe_invoice_value(invoice_date),
                            "currency": safe_invoice_value(currency),
                            "subtotal": parse_optional_amount(subtotal),
                            "vat_amount": parse_optional_amount(vat_amount),
                            "total_amount": parse_optional_amount(total_amount),
                        }
                    )
                except (ValueError, TypeError) as exc:
                    st.error(f"Please correct the invoice values: {exc}")
                else:
                    REPOSITORY.review_invoice(
                        selected_id,
                        verified.model_dump(mode="json"),
                        decision,
                        review_notes.strip(),
                        datetime.now().isoformat(timespec="seconds"),
                    )
                    st.success(f"Invoice saved as {decision}.")
                    st.rerun()

    with decision_column:
        with st.container(border=True):
            section_heading("OCR audit")
            st.caption(f"Extraction model: {record['model_id'] or 'Not available'}")
            st.download_button(
                "Download raw OCR audit",
                data=record["ocr_raw_json"].encode("utf-8"),
                file_name=f"{selected_id}_ocr.json",
                mime="application/json",
                key="download_raw_ocr_audit_button",
                width="stretch",
            )
            with st.expander("View original OCR text"):
                st.text(record["ocr_text"] or "No OCR text was captured.")
            with st.expander("View raw OCR JSON"):
                st.code(record["ocr_raw_json"], language="json")
            if record["processing_error"]:
                st.error(record["processing_error"])


def invoice_history():
    page_header(
        "Invoice History",
        "Review every processed invoice, including approved and rejected records.",
    )
    df = REPOSITORY.list_invoices()

    filter_column, count_column = st.columns([1, 2])
    with filter_column:
        status_filter = st.selectbox(
            "Filter by status",
            [
                "All",
                "Processing",
                "Pending Review",
                "Approved",
                "Needs Correction",
                "Rejected",
            ],
        )
    if status_filter != "All":
        df = df[df["status"] == status_filter]

    with count_column:
        st.markdown(
            f'<div class="subtle-copy" style="padding-top: 2rem;">Showing {len(df)} invoice(s)</div>',
            unsafe_allow_html=True,
        )

    if df.empty:
        st.markdown(
            '<div class="empty-state">No invoice history matches this filter.</div>',
            unsafe_allow_html=True,
        )
        return

    display_df = df[
        [
            "uploaded_at",
            "supplier",
            "supplier_contact",
            "invoice_number",
            "invoice_date",
            "currency",
            "subtotal",
            "vat_amount",
            "amount",
            "status",
            "model_id",
            "ocr_confidence",
            "processing_error",
        ]
    ].rename(
        columns={
            "uploaded_at": "Uploaded",
            "supplier": "Supplier",
            "supplier_contact": "Supplier contact",
            "invoice_number": "Invoice number",
            "invoice_date": "Invoice date",
            "currency": "Currency",
            "subtotal": "Subtotal",
            "vat_amount": "VAT / tax",
            "amount": "Total amount",
            "status": "Status",
            "model_id": "AI model",
            "ocr_confidence": "OCR confidence",
            "processing_error": "Processing note",
        }
    )
    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Subtotal": st.column_config.NumberColumn(format="%.2f"),
            "VAT / tax": st.column_config.NumberColumn(format="%.2f"),
            "Total amount": st.column_config.NumberColumn(format="%.2f"),
            "OCR confidence": st.column_config.NumberColumn(
                format="%.0%%",
                help="Average OCR recognition confidence",
            ),
        },
    )
    st.download_button(
        "Download Invoice History (CSV)",
        data=display_df.to_csv(index=False).encode("utf-8"),
        file_name="invoice_history.csv",
        mime="text/csv",
        key="download_invoice_history_csv_button",
    )


def reports():
    page_header(
        "Invoice Reports",
        "Track extraction performance, OCR quality and invoice processing trends.",
    )
    df = REPOSITORY.list_invoices()

    if df.empty:
        st.markdown(
            '<div class="empty-state">Upload invoices to start generating reports.</div>',
            unsafe_allow_html=True,
        )
        return

    successful = df[df["extraction_json"] != "{}"]
    confidence = pd.to_numeric(df["ocr_confidence"], errors="coerce")
    success_rate = len(successful) / max(len(df), 1)
    average_confidence = confidence.dropna().mean()
    report_columns = st.columns(4)
    report_metrics = [
        ("Total invoices", len(df), "▤", "rose"),
        ("Extraction success rate", f"{success_rate:.0%}", "✓", "violet"),
        (
            "Average OCR confidence",
            f"{average_confidence:.0%}" if pd.notna(average_confidence) else "—",
            "◉",
            "blue",
        ),
        (
            "Invoices needing review",
            int((df["status"] == "Pending Review").sum()),
            "◷",
            "lime",
        ),
    ]
    for column, (label, value, icon, tone) in zip(report_columns, report_metrics):
        with column:
            metric_card(label, value, icon, tone)

    st.write("")
    status_column, value_column = st.columns(2, gap="large")
    with status_column:
        with st.container(border=True):
            section_heading("Invoices by processing status")
            status_counts = df["status"].value_counts()
            st.bar_chart(status_counts, color="#7251e8")

    with value_column:
        with st.container(border=True):
            section_heading("Extracted invoice value by status")
            amount_by_status = (
                df.assign(amount=pd.to_numeric(df["amount"], errors="coerce"))
                .groupby("status")["amount"]
                .sum(min_count=1)
                .dropna()
            )
            st.bar_chart(amount_by_status, color="#a98bf5")

    st.write("")
    with st.container(border=True):
        section_heading("Extraction performance by model")
        model_df = df[df["model_id"].notna() & (df["model_id"] != "")].copy()
        if model_df.empty:
            st.info("Model performance will appear after the first extraction.")
        else:
            model_df["extraction_succeeded"] = model_df["extraction_json"] != "{}"
            model_df["ocr_confidence"] = pd.to_numeric(
                model_df["ocr_confidence"], errors="coerce"
            )
            performance = model_df.groupby("model_id").agg(
                invoices=("id", "count"),
                successful_extractions=("extraction_succeeded", "sum"),
                average_ocr_confidence=("ocr_confidence", "mean"),
            )
            performance["success_rate"] = (
                performance["successful_extractions"] / performance["invoices"]
            )
            st.dataframe(
                performance.reset_index().rename(
                    columns={
                        "model_id": "AI model",
                        "invoices": "Invoices",
                        "successful_extractions": "Successful extractions",
                        "average_ocr_confidence": "Average OCR confidence",
                        "success_rate": "Success rate",
                    }
                ),
                width="stretch",
                hide_index=True,
                column_config={
                    "Average OCR confidence": st.column_config.NumberColumn(
                        format="%.0%%"
                    ),
                    "Success rate": st.column_config.NumberColumn(format="%.0%%"),
                },
            )


apply_app_styles()

pages = [
    st.Page(dashboard, title="Dashboard", icon="📊", default=True),
    st.Page(upload_invoices, title="Upload Invoices", icon="📤"),
    st.Page(review_queue, title="Review Queue", icon="🔎"),
    st.Page(invoice_history, title="Invoice History", icon="📚"),
    st.Page(reports, title="Reports", icon="📈"),
]

navigation = st.navigation(pages)

with st.sidebar:
    st.markdown(
        """
        <div class="brand-lockup">
            <span class="brand-mark">I</span>
            <span class="brand-name">Invoice Studio</span>
        </div>
        <div class="brand-caption">Your invoice workspace</div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

navigation.run()
