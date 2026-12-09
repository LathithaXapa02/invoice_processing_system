import json
import logging
import os
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

import pandas as pd


LOGGER = logging.getLogger(__name__)
INVOICE_COLUMNS = [
    "id",
    "filename",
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
    "notes",
    "model_id",
    "page_count",
    "ocr_confidence",
    "ocr_text",
    "ocr_raw_json",
    "extraction_json",
    "reviewed_json",
    "review_reason",
    "processing_error",
    "reviewed_at",
]


def _optional_float(value):
    if value is None or pd.isna(value) or value == "":
        return None
    return float(value)


def _optional_text(value):
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


class InvoiceRepository:
    def __init__(self, database_path: Path, legacy_csv_path: Path | None = None):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )
        if os.name == "posix":
            self.database_path.parent.chmod(0o700)
        self.legacy_csv_path = legacy_csv_path
        self._initialize()
        if os.name == "posix":
            self.database_path.chmod(0o600)
        if self.legacy_csv_path is not None:
            self._migrate_legacy_csv()

    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _initialize(self):
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS invoices (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    uploaded_at TEXT NOT NULL,
                    supplier TEXT,
                    supplier_contact TEXT,
                    invoice_number TEXT,
                    invoice_date TEXT,
                    currency TEXT,
                    subtotal REAL,
                    vat_amount REAL,
                    amount REAL,
                    status TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    model_id TEXT,
                    page_count INTEGER NOT NULL DEFAULT 0,
                    ocr_confidence REAL,
                    ocr_text TEXT NOT NULL DEFAULT '',
                    ocr_raw_json TEXT NOT NULL DEFAULT '{}',
                    extraction_json TEXT NOT NULL DEFAULT '{}',
                    reviewed_json TEXT,
                    review_reason TEXT NOT NULL DEFAULT '[]',
                    processing_error TEXT,
                    reviewed_at TEXT
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_invoices_status ON invoices(status)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_invoices_uploaded_at "
                "ON invoices(uploaded_at)"
            )

    def _migrate_legacy_csv(self):
        if not self.legacy_csv_path.exists():
            return
        with closing(self._connect()) as connection:
            existing_count = connection.execute(
                "SELECT COUNT(*) FROM invoices"
            ).fetchone()[0]
        if existing_count:
            return

        legacy = pd.read_csv(self.legacy_csv_path, dtype=str)
        migrated_count = 0
        with closing(self._connect()) as connection, connection:
            for _, row in legacy.iterrows():
                invoice_id = _optional_text(row.get("id")) or uuid.uuid4().hex[:8]
                filename = _optional_text(row.get("filename"))
                status = _optional_text(row.get("status")) or "Pending Review"
                amount = _optional_float(row.get("amount"))
                if not filename:
                    LOGGER.warning(
                        "Skipping legacy invoice %s without a document filename",
                        invoice_id,
                    )
                    continue
                extraction = {
                    "supplier_name": _optional_text(row.get("supplier")),
                    "supplier_contact": None,
                    "invoice_number": _optional_text(row.get("invoice_number")),
                    "invoice_date": None,
                    "currency": None,
                    "subtotal": None,
                    "vat_amount": None,
                    "total_amount": amount,
                }
                connection.execute(
                    """
                    INSERT OR IGNORE INTO invoices (
                        id, filename, uploaded_at, supplier, invoice_number,
                        amount, status, notes, extraction_json, reviewed_json,
                        review_reason
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        invoice_id,
                        filename,
                        _optional_text(row.get("uploaded_at")) or "",
                        extraction["supplier_name"],
                        extraction["invoice_number"],
                        amount,
                        status,
                        _optional_text(row.get("notes")) or "",
                        json.dumps(extraction, allow_nan=False),
                        (
                            json.dumps(extraction, allow_nan=False)
                            if status == "Approved"
                            else None
                        ),
                        json.dumps(["Migrated from the legacy invoice CSV"]),
                    ),
                )
                migrated_count += 1
        LOGGER.info("Migrated %s invoices from the legacy CSV", migrated_count)

    def create_invoice(
        self,
        invoice_id: str,
        filename: str,
        uploaded_at: str,
        page_count: int,
    ):
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO invoices (
                    id, filename, uploaded_at, status, page_count
                ) VALUES (?, ?, ?, 'Processing', ?)
                """,
                (invoice_id, filename, uploaded_at, page_count),
            )

    def record_ocr(
        self,
        invoice_id: str,
        text: str,
        raw_json: str,
        page_count: int,
        confidence: float | None,
    ):
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                """
                UPDATE invoices
                SET ocr_text = ?, ocr_raw_json = ?, page_count = ?,
                    ocr_confidence = ?
                WHERE id = ?
                """,
                (text, raw_json, page_count, confidence, invoice_id),
            )
            if cursor.rowcount != 1:
                raise KeyError(f"Invoice {invoice_id!r} does not exist.")

    def record_extraction(
        self,
        invoice_id: str,
        values: dict,
        model_id: str,
        review_reasons: list[str],
    ):
        serialized = json.dumps(values, ensure_ascii=False, allow_nan=False)
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                """
                UPDATE invoices
                SET supplier = ?, supplier_contact = ?, invoice_number = ?,
                    invoice_date = ?, currency = ?, subtotal = ?, vat_amount = ?,
                    amount = ?, model_id = ?, extraction_json = ?,
                    status = 'Pending Review', review_reason = ?,
                    processing_error = NULL
                WHERE id = ?
                """,
                (
                    values["supplier_name"],
                    values["supplier_contact"],
                    values["invoice_number"],
                    values["invoice_date"],
                    values["currency"],
                    values["subtotal"],
                    values["vat_amount"],
                    values["total_amount"],
                    model_id,
                    serialized,
                    json.dumps(review_reasons, ensure_ascii=False),
                    invoice_id,
                ),
            )
            if cursor.rowcount != 1:
                raise KeyError(f"Invoice {invoice_id!r} does not exist.")

    def record_failure(
        self,
        invoice_id: str,
        error: str,
        model_id: str | None = None,
    ):
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                """
                UPDATE invoices
                SET status = 'Pending Review', model_id = ?,
                    processing_error = ?,
                    review_reason = ?
                WHERE id = ?
                """,
                (
                    model_id,
                    error,
                    json.dumps([error], ensure_ascii=False),
                    invoice_id,
                ),
            )
            if cursor.rowcount != 1:
                raise KeyError(f"Invoice {invoice_id!r} does not exist.")

    def review_invoice(
        self,
        invoice_id: str,
        values: dict,
        decision: str,
        notes: str,
        reviewed_at: str,
    ):
        if decision not in {"Approved", "Rejected", "Needs Correction"}:
            raise ValueError(f"Unsupported review decision: {decision}")
        serialized = json.dumps(values, ensure_ascii=False, allow_nan=False)
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                """
                UPDATE invoices
                SET supplier = ?, supplier_contact = ?, invoice_number = ?,
                    invoice_date = ?, currency = ?, subtotal = ?, vat_amount = ?,
                    amount = ?, reviewed_json = ?, status = ?, notes = ?,
                    reviewed_at = ?, review_reason = '[]', processing_error = NULL
                WHERE id = ?
                """,
                (
                    values["supplier_name"],
                    values["supplier_contact"],
                    values["invoice_number"],
                    values["invoice_date"],
                    values["currency"],
                    values["subtotal"],
                    values["vat_amount"],
                    values["total_amount"],
                    serialized,
                    decision,
                    notes,
                    reviewed_at,
                    invoice_id,
                ),
            )
            if cursor.rowcount != 1:
                raise KeyError(f"Invoice {invoice_id!r} does not exist.")

    def get_invoice(self, invoice_id: str) -> dict | None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT * FROM invoices WHERE id = ?", (invoice_id,)
            ).fetchone()
        return dict(row) if row is not None else None

    def list_invoices(self, status: str | None = None) -> pd.DataFrame:
        query = "SELECT * FROM invoices"
        params = ()
        if status is not None:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY uploaded_at DESC"
        with closing(self._connect()) as connection:
            return pd.read_sql_query(query, connection, params=params)
