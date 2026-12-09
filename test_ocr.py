
import pytesseract
from PIL import Image

# Tell Python where Tesseract is installed
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

# Open the sample invoice image
image = Image.open("test_invoices/sample_invoice.png")

# Extract text using OCR
extracted_text = pytesseract.image_to_string(image)

# Display the extracted text
print("===== OCR RESULTS =====")
print(extracted_text)
