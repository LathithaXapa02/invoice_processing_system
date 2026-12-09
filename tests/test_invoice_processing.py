import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from PIL import Image
import io
import requests

from invoice_processing.database import InvoiceRepository
from invoice_processing.models import available_models, load_models
from invoice_processing.ocr import InvoiceOCR, OCRProcessingError
from invoice_processing.openrouter import ExtractionError, OpenRouterClient
from invoice_processing.processor import process_invoice
from invoice_processing.schema import InvoiceExtraction
from invoice_processing.storage import (
    DocumentStorage,
    UploadValidationError,
    validate_document,
)


VALID_EXTRACTION = {
    "supplier_name": "Acme Ltd",
    "supplier_contact": None,
    "invoice_number": "INV-7",
    "invoice_date": "2026-01-03",
    "currency": "ZAR",
    "subtotal": 100.0,
    "vat_amount": 15.0,
    "total_amount": 115.0,
}


class FakeResponse:
    def __init__(self, body, status_code=200):
        self.body = body
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            error = requests.HTTPError("request failed")
            error.response = Mock(status_code=self.status_code)
            raise error

    def json(self):
        return self.body


class FakeSession:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.kwargs = None

    def post(self, *args, **kwargs):
        self.url = args[0]
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return self.response


class FakeOCRService:
    def process(self, path):
        self.last_path = path
        return Mock(
            text="Invoice INV-7\nAcme Ltd\nTotal ZAR 115",
            pages=[Mock(page_number=1)],
            average_confidence=0.93,
            raw_output={"engine": "PaddleOCR", "pages": []},
        )


class FakeOpenRouterClient:
    def extract(self, model_id, text):
        self.last_request = (model_id, text)
        return InvoiceExtraction.model_validate(
            {
                **VALID_EXTRACTION,
                "supplier_contact": None,
            }
        )


class InvoiceProcessingTests(unittest.TestCase):
    def test_catalog_config_contains_verified_enabled_models(self):
        models = load_models()
        enabled_ids = {model.model_id for model in available_models()}
        self.assertIn("openai/gpt-4o-mini", enabled_ids)
        self.assertIn("~google/gemini-flash-latest", enabled_ids)
        self.assertIn("meta-llama/llama-3.3-70b-instruct", enabled_ids)
        claude = next(model for model in models if model.key == "claude-3-5-haiku")
        self.assertFalse(claude.enabled)
        self.assertIsNone(claude.model_id)

    def test_schema_rejects_missing_keys_unexpected_types_and_bad_dates(self):
        with self.assertRaises(ValueError):
            InvoiceExtraction.model_validate(
                {key: value for key, value in VALID_EXTRACTION.items() if key != "currency"}
            )
        with self.assertRaises(ValueError):
            InvoiceExtraction.model_validate(
                {**VALID_EXTRACTION, "subtotal": "100.00"}
            )
        with self.assertRaises(ValueError):
            InvoiceExtraction.model_validate(
                {**VALID_EXTRACTION, "invoice_date": "03/01/2026"}
            )
        parsed = InvoiceExtraction.model_validate(
            {**VALID_EXTRACTION, "supplier_contact": ""}
        )
        self.assertIsNone(parsed.supplier_contact)

    def test_openrouter_uses_json_mode_and_validates_common_schema(self):
        body = {"choices": [{"message": {"content": json.dumps(VALID_EXTRACTION)}}]}
        session = FakeSession(FakeResponse(body))
        client = OpenRouterClient(api_key="test-key", session=session)

        result = client.extract("openai/gpt-4o-mini", "Invoice INV-7")

        self.assertEqual(result.invoice_number, "INV-7")
        self.assertEqual(
            session.kwargs["json"]["response_format"],
            {
                "type": "json_schema",
                "json_schema": {
                    "name": "invoice_extraction",
                    "strict": True,
                    "schema": InvoiceExtraction.model_json_schema(),
                },
            },
        )

    def test_openrouter_rejects_invalid_json_and_handles_timeout(self):
        invalid = FakeSession(
            FakeResponse({"choices": [{"message": {"content": "{not-json"}}]})
        )
        with self.assertRaises(ExtractionError):
            OpenRouterClient(api_key="test-key", session=invalid).extract(
                "openai/gpt-4o-mini", "Invoice"
            )

        timeout = FakeSession(error=requests.Timeout())
        with self.assertRaisesRegex(ExtractionError, "timed out"):
            OpenRouterClient(api_key="test-key", session=timeout).extract(
                "openai/gpt-4o-mini", "Invoice"
            )

        wrong_schema = FakeSession(
            FakeResponse(
                {
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {**VALID_EXTRACTION, "subtotal": "100.00"}
                                )
                            }
                        }
                    ]
                }
            )
        )
        with self.assertRaisesRegex(ExtractionError, "invoice schema"):
            OpenRouterClient(api_key="test-key", session=wrong_schema).extract(
                "openai/gpt-4o-mini", "Invoice"
            )

    def test_upload_validation_and_private_generated_storage(self):
        image_bytes = io.BytesIO()
        Image.new("RGB", (20, 20), color="white").save(image_bytes, format="PNG")
        content = image_bytes.getvalue()
        with self.assertRaises(UploadValidationError):
            validate_document(content, "invoice.png", 4)
        with tempfile.TemporaryDirectory() as temporary_directory:
            storage = DocumentStorage(Path(temporary_directory), 1024)
            filename, pages = storage.save(content, "../../invoice.png")
            self.assertEqual(pages, 1)
            self.assertEqual(Path(filename).name, filename)
            self.assertEqual(storage.path_for(filename).read_bytes(), content)
            if os.name == "posix":
                self.assertEqual(
                    storage.path_for(filename).stat().st_mode & 0o777,
                    0o600,
                )

    def test_ocr_supports_v3_json_results_and_preserves_page_geometry(self):
        class FakeV3Result:
            json = {
                "res": {
                    "rec_texts": ["Invoice 7"],
                    "rec_scores": [0.91],
                    "rec_polys": [[[1, 2], [9, 2], [9, 5], [1, 5]]],
                }
            }

        class FakeV3Engine:
            def predict(self, input):
                self.input = input
                return [FakeV3Result()]

        with tempfile.TemporaryDirectory() as temporary_directory:
            image_path = Path(temporary_directory) / "invoice.png"
            image_path.write_bytes(b"placeholder")
            result = InvoiceOCR(engine=FakeV3Engine()).process(image_path)

        self.assertIn("--- Page 1 ---", result.text)
        self.assertEqual(result.pages[0].regions[0]["bbox"], [1, 2, 9, 5])
        self.assertAlmostEqual(result.average_confidence, 0.91)

    def test_ocr_renders_each_pdf_page_in_order(self):
        import pymupdf

        class FakeV3Result:
            json = {
                "res": {
                    "rec_texts": ["Page invoice"],
                    "rec_scores": [0.9],
                    "rec_polys": [[[1, 1], [4, 1], [4, 3], [1, 3]]],
                }
            }

        class FakeV3Engine:
            def predict(self, input):
                self.last_input = input
                return [FakeV3Result()]

        with tempfile.TemporaryDirectory() as temporary_directory:
            pdf_path = Path(temporary_directory) / "two-pages.pdf"
            document = pymupdf.open()
            document.new_page()
            document.new_page()
            document.save(pdf_path)
            document.close()
            result = InvoiceOCR(engine=FakeV3Engine()).process(pdf_path)

        self.assertEqual([page.page_number for page in result.pages], [1, 2])
        self.assertEqual(result.text.count("Page invoice"), 2)

    def test_invoice_processing_persists_extraction_and_routes_to_review(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            repository = InvoiceRepository(root / "invoices.sqlite3")
            repository.create_invoice("test-1", "stored.pdf", "2026-01-01", 1)

            extraction, _ = process_invoice(
                invoice_id="test-1",
                stored_path=root / "stored.pdf",
                model_id="openai/gpt-4o-mini",
                repository=repository,
                ocr_service=FakeOCRService(),
                openrouter_client=FakeOpenRouterClient(),
            )
            record = repository.get_invoice("test-1")

            self.assertIsNone(extraction.supplier_contact)
            self.assertEqual(record["status"], "Pending Review")
            self.assertIn("supplier_contact", record["review_reason"])
            self.assertIn("Invoice INV-7", record["ocr_text"])
            self.assertIn("PaddleOCR", record["ocr_raw_json"])

    def test_ocr_failure_remains_in_review_queue(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            repository = InvoiceRepository(root / "invoices.sqlite3")
            repository.create_invoice("test-2", "stored.pdf", "2026-01-01", 1)

            class FailedOCR:
                def process(self, path):
                    self.last_path = path
                    raise OCRProcessingError("Unreadable document")

            with self.assertRaises(OCRProcessingError):
                process_invoice(
                    invoice_id="test-2",
                    stored_path=root / "stored.pdf",
                    model_id="openai/gpt-4o-mini",
                    repository=repository,
                    ocr_service=FailedOCR(),
                    openrouter_client=FakeOpenRouterClient(),
                )

            record = repository.get_invoice("test-2")
            self.assertEqual(record["status"], "Pending Review")
            self.assertEqual(record["processing_error"], "Unreadable document")

    def test_review_updates_final_fields_without_overwriting_ai_audit(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            repository = InvoiceRepository(Path(temporary_directory) / "invoices.sqlite3")
            repository.create_invoice("test-3", "stored.pdf", "2026-01-01", 1)
            original = InvoiceExtraction.model_validate(VALID_EXTRACTION)
            repository.record_extraction(
                "test-3",
                original.model_dump(mode="json"),
                "openai/gpt-4o-mini",
                ["Human verification required before approval"],
            )
            verified_values = {
                **VALID_EXTRACTION,
                "supplier_name": "Verified Acme Ltd",
            }

            repository.review_invoice(
                "test-3",
                verified_values,
                "Approved",
                "Matched to source document",
                "2026-01-02T10:00:00",
            )
            record = repository.get_invoice("test-3")

            self.assertEqual(record["status"], "Approved")
            self.assertEqual(record["supplier"], "Verified Acme Ltd")
            self.assertEqual(
                json.loads(record["extraction_json"])["supplier_name"],
                "Acme Ltd",
            )
            self.assertEqual(
                json.loads(record["reviewed_json"])["supplier_name"],
                "Verified Acme Ltd",
            )

    def test_legacy_csv_is_migrated_once_into_sqlite(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            legacy_csv = root / "invoices.csv"
            legacy_csv.write_text(
                "id,filename,uploaded_at,supplier,invoice_number,amount,status,notes\n"
                "legacy-1,old_invoice.pdf,2025-12-01 10:00,Old Supplier,0007,99.5,Approved,Checked\n",
                encoding="utf-8",
            )

            repository = InvoiceRepository(root / "invoices.sqlite3", legacy_csv)
            record = repository.get_invoice("legacy-1")

            self.assertEqual(record["status"], "Approved")
            self.assertEqual(record["invoice_number"], "0007")
            self.assertEqual(record["amount"], 99.5)
            self.assertIsNone(record["currency"])
            self.assertEqual(
                json.loads(record["reviewed_json"])["total_amount"],
                99.5,
            )


if __name__ == "__main__":
    unittest.main()
