
from ocr_utils import extract_text_from_invoice

# Test using our sample invoice image
file_path = "test_invoices/sample_invoice.png"

try:
    extracted_text = extract_text_from_invoice(file_path)

    print("===== INVOICE TEXT EXTRACTED =====")
    print(extracted_text)

    if extracted_text.strip():
        print("\nSUCCESS: OCR module is working!")
    else:
        print("\nWARNING: No text was extracted.")

except Exception as error:
    print(f"OCR test failed: {error}")
