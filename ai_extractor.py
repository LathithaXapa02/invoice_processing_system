
import os
import json
import requests
from dotenv import load_dotenv

# Load API settings from the .env file
load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "openai/gpt-4o-mini"
)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

def extract_invoice_fields(invoice_text):
    """
    Use OpenRouter AI to extract structured information
    from OCR text.
    """

    if not OPENROUTER_API_KEY:
        raise ValueError("OpenRouter API key is missing.")

    if not invoice_text or not invoice_text.strip():
        raise ValueError("No invoice text was provided.")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    prompt = f"""
You are an expert invoice data extraction assistant.

Extract the following fields from the invoice text:

- supplier_name
- invoice_number
- invoice_date
- currency
- subtotal
- tax_amount
- total_amount

IMPORTANT RULES:

1. Extract the final amount payable as total_amount.
2. Look for labels such as Total, Grand Total,
   Invoice Total, Total Due, or Amount Due.
3. Do not confuse subtotal or VAT with the final total.
4. Use the exact monetary amounts shown in the invoice.
5. Use numbers only for monetary amounts, without currency symbols.
6. Do not guess missing information.
7. Use null if a field cannot be found.
8. Return ONLY valid JSON.

Invoice text:
{invoice_text}
"""

    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0,
        "response_format": {
            "type": "json_object"
        }
    }

    response = requests.post(
        OPENROUTER_URL,
        headers=headers,
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    result = response.json()

    ai_content = result["choices"][0]["message"]["content"]

    if not ai_content:
        raise ValueError("The AI returned an empty response.")

    return json.loads(ai_content)