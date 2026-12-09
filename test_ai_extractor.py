
from ocr_utils import extract_text_from_invoice
from ai_extractor import extract_invoice_fields
import json

# Use our sample invoice
file_path = "test_invoices/sample_invoice.png"

try:
    print("Reading invoice with OCR...")

    invoice_text = extract_text_from_invoice(file_path)

    print("Sending invoice text to OpenRouter AI...")

    invoice_data = extract_invoice_fields(invoice_text)

    print("\n===== AI EXTRACTED INVOICE DATA =====")
    print(json.dumps(invoice_data, indent=4))

    print("\nSUCCESS: OpenRouter AI extraction is working!")

except Exception as error:
    print("\nAI extraction test failed:")
    print(error)