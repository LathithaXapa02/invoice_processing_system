
import io
from pathlib import Path

import pymupdf as fitz
import pytesseract
from PIL import Image


# Tell Python where Tesseract is installed
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_text_from_image(image):
    """Extract text from an invoice image."""
    return pytesseract.image_to_string(image)


def extract_text_from_invoice(file_path):
    """
    Extract text from PDF and image invoices.
    Supports text-based PDFs, scanned PDFs and images.
    """

    file_path = Path(file_path)
    extracted_text = ""

    if file_path.suffix.lower() == ".pdf":

        document = fitz.open(file_path)

        for page in document:
            # First try extracting existing PDF text
            page_text = page.get_text().strip()

            if page_text:
                extracted_text += page_text + "\n"

            else:
                # If the PDF is scanned, use OCR
                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    alpha=False
                )

                image = Image.open(
                    io.BytesIO(pix.tobytes("png"))
                )

                extracted_text += (
                    extract_text_from_image(image) + "\n"
                )

        document.close()

    else:
        # Process PNG and JPG invoice images
        image = Image.open(file_path)
        extracted_text = extract_text_from_image(image)

    return extracted_text.strip()
