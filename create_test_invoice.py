
from PIL import Image, ImageDraw, ImageFont

# Create a white invoice image
image = Image.new("RGB", (1000, 1200), "white")
draw = ImageDraw.Draw(image)

# Use a standard font
font = ImageFont.truetype("arial.ttf", 30)
bold = ImageFont.truetype("arialbd.ttf", 36)

invoice_text = [
    ("ABC OFFICE SUPPLIES (PTY) LTD", bold),
    ("", font),
    ("TAX INVOICE", bold),
    ("Invoice Number: INV-2026-045", font),
    ("Invoice Date: 09 December 2026", font),
    ("Customer: Bright Business Solutions", font),
    ("Currency: ZAR", font),
    ("", font),
    ("Description                  Amount", font),
    ("Office desks                    5000.00", font),
    ("Office chairs                   6000.00", font),
    ("Printing paper                   850.00", font),
    ("Printer cartridges              1800.00", font),
    ("", font),
    ("Subtotal:                    13650.00", font),
    ("VAT (15%):                    2047.50", font),
    ("TOTAL:                       15697.50", bold),
]

y = 60

for text, selected_font in invoice_text:
    draw.text((60, y), text, fill="black", font=selected_font)
    y += 60

# Save image inside test_invoices
image.save("test_invoices/sample_invoice.png")

print("Sample invoice image created successfully!")
