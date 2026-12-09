# Invoice Processing System

A five-page Streamlit application for invoice upload, PaddleOCR extraction,
OpenRouter-backed structured data extraction, human review, and SQLite history.

## Run in Ubuntu or WSL

Use Python 3.11 in a virtual environment. Install PaddlePaddle and
PaddleOCR from the compatible package versions for your CPU/GPU and Python
runtime; Paddle's official installation matrix may require a separate install
command for CUDA:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `OPENROUTER_API_KEY` in `.env`, then run:

```bash
streamlit run app.py
```

Never commit `.env`. The checked-in `.env.example` contains placeholders only.

## Models

Model names and IDs are centralized in [`config/models.json`](config/models.json).
The enabled IDs were checked against OpenRouter's public
[model catalog](https://openrouter.ai/api/v1/models). The application offers
GPT-4o Mini, Gemini Flash (latest alias), and Llama 3.3 70B. The catalog did not
list Claude 3.5 Haiku at implementation time, so that entry is shown as
unavailable instead of guessing an ID. Add a verified ID and set `enabled` to
`true` in the configuration to make a model selectable. All enabled models use
the same validated Pydantic schema and JSON response mode.

## Processing and review

- PDFs are rendered page by page with PyMuPDF; PDF and image files are read with
  PaddleOCR. OCR text, page numbers, text-region boxes, confidence scores, and
  raw OCR output are retained for audit.
- Uploads are size/page/dimension checked and stored under generated filenames.
  On POSIX systems the upload directory is restricted to the current user.
- AI output is never used to calculate missing invoice amounts. Missing fields,
  low OCR confidence, OCR errors, and API errors remain in the human Review Queue.
- SQLite is the application database at `data/invoices.sqlite3` by default.
  Existing `data/invoices.csv` entries are imported on first database creation.
- Set `INVOICE_DB_PATH`, `INVOICE_STORAGE_DIR`, `MAX_UPLOAD_MB`,
  `MAX_PDF_PAGES`, and `PADDLEOCR_LANG` in `.env` to configure local storage and
  validation limits. Relative paths resolve from the project directory.
