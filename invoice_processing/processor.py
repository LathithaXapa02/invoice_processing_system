import json

from invoice_processing.database import InvoiceRepository
from invoice_processing.ocr import InvoiceOCR, OCRProcessingError, serialize_ocr_result
from invoice_processing.openrouter import ExtractionError, OpenRouterClient
from invoice_processing.schema import InvoiceExtraction


def missing_fields(extraction: InvoiceExtraction) -> list[str]:
    return [
        field_name
        for field_name, value in extraction.model_dump().items()
        if value is None
    ]


def process_invoice(
    invoice_id: str,
    stored_path,
    model_id: str,
    repository: InvoiceRepository,
    ocr_service: InvoiceOCR,
    openrouter_client: OpenRouterClient,
):
    try:
        ocr_result = ocr_service.process(stored_path)
    except OCRProcessingError as exc:
        repository.record_failure(invoice_id, str(exc), model_id)
        raise

    raw_ocr_json = serialize_ocr_result(ocr_result)
    repository.record_ocr(
        invoice_id,
        ocr_result.text,
        raw_ocr_json,
        len(ocr_result.pages),
        ocr_result.average_confidence,
    )
    if not ocr_result.text.strip():
        error = "OCR returned no readable text; verify the document manually."
        repository.record_failure(invoice_id, error, model_id)
        raise OCRProcessingError(error)

    try:
        extraction = openrouter_client.extract(model_id, ocr_result.text)
    except ExtractionError as exc:
        repository.record_failure(invoice_id, str(exc), model_id)
        raise

    reasons = []
    missing = missing_fields(extraction)
    if missing:
        reasons.append(f"Missing fields: {', '.join(missing)}")
    if (
        ocr_result.average_confidence is not None
        and ocr_result.average_confidence < 0.65
    ):
        reasons.append("OCR confidence is below 65%")
    if not reasons:
        reasons.append("Human verification required before approval")

    repository.record_extraction(
        invoice_id,
        extraction.model_dump(mode="json"),
        model_id,
        reasons,
    )
    return extraction, ocr_result


def extraction_from_json(payload: str) -> InvoiceExtraction:
    values = json.loads(payload or "{}")
    if not isinstance(values, dict):
        raise ValueError("Stored extraction is not a JSON object.")
    fields = InvoiceExtraction.model_fields
    normalized = {name: values.get(name) for name in fields}
    return InvoiceExtraction.model_validate(normalized)
