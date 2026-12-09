import json
import logging
import math
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any


LOGGER = logging.getLogger(__name__)


class OCRProcessingError(Exception):
    """An uploaded document could not be read by the OCR engine."""


@dataclass(frozen=True)
class OCRPage:
    page_number: int
    text: str
    confidence: float | None
    regions: list[dict[str, Any]]


@dataclass(frozen=True)
class OCRResult:
    text: str
    pages: list[OCRPage]
    raw_output: dict[str, Any]

    @property
    def average_confidence(self) -> float | None:
        scores = [
            page.confidence
            for page in self.pages
            if page.confidence is not None
        ]
        if not scores:
            return None
        return sum(scores) / len(scores)


def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if hasattr(value, "tolist"):
        return _jsonable(value.tolist())
    if hasattr(value, "item"):
        return _jsonable(value.item())
    if value is None or isinstance(value, (str, int, float, bool)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return value
    return str(value)


def _bounds(points: Any) -> list[float] | None:
    try:
        coordinates = [
            (float(point[0]), float(point[1]))
            for point in points
        ]
        if not coordinates:
            return None
        xs, ys = zip(*coordinates)
        return [min(xs), min(ys), max(xs), max(ys)]
    except (TypeError, ValueError, IndexError):
        return None


def _parse_v3_result(result: Any, page_number: int) -> tuple[OCRPage, dict]:
    payload = getattr(result, "json", result)
    if callable(payload):
        payload = payload()
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise OCRProcessingError("PaddleOCR returned invalid JSON.") from exc
    if not isinstance(payload, dict):
        raise OCRProcessingError("PaddleOCR returned an unsupported result.")

    data = payload.get("res", payload)
    if not isinstance(data, dict):
        raise OCRProcessingError("PaddleOCR returned an unsupported page result.")

    texts = data.get("rec_texts", [])
    scores = data.get("rec_scores", [])
    polygons = data.get("rec_polys", data.get("dt_polys", []))
    regions = []
    for index, text in enumerate(texts):
        score = scores[index] if index < len(scores) else None
        polygon = polygons[index] if index < len(polygons) else None
        try:
            confidence = float(score) if score is not None else None
        except (TypeError, ValueError):
            confidence = None
        regions.append(
            {
                "text": str(text),
                "confidence": confidence,
                "bbox": _bounds(polygon) if polygon is not None else None,
            }
        )

    page_text = "\n".join(
        region["text"] for region in regions if region["text"].strip()
    )
    confidence_values = [
        region["confidence"]
        for region in regions
        if region["confidence"] is not None
    ]
    page_confidence = (
        sum(confidence_values) / len(confidence_values)
        if confidence_values
        else None
    )
    return (
        OCRPage(page_number, page_text, page_confidence, regions),
        _jsonable(payload),
    )


def _parse_v2_result(result: Any, page_number: int) -> tuple[OCRPage, list]:
    lines = result or []
    regions = []
    for line in lines:
        try:
            polygon, recognition = line
            text, score = recognition
            confidence = float(score)
            regions.append(
                {
                    "text": str(text),
                    "confidence": confidence,
                    "bbox": _bounds(polygon),
                }
            )
        except (TypeError, ValueError, IndexError):
            LOGGER.debug("Ignoring unsupported PaddleOCR line on page %s", page_number)

    page_text = "\n".join(
        region["text"] for region in regions if region["text"].strip()
    )
    scores = [region["confidence"] for region in regions]
    page_confidence = sum(scores) / len(scores) if scores else None
    return OCRPage(page_number, page_text, page_confidence, regions), _jsonable(lines)


def _recognize(engine: Any, image_path: str, page_number: int) -> tuple[OCRPage, Any]:
    if callable(getattr(engine, "predict", None)):
        result = engine.predict(input=image_path)
        results = list(result)
        if not results:
            return OCRPage(page_number, "", None, []), []
        page, raw = _parse_v3_result(results[0], page_number)
        return page, raw

    result = engine.ocr(image_path, cls=True)
    page_result = result[0] if result else []
    page, raw = _parse_v2_result(page_result, page_number)
    return page, raw


@lru_cache(maxsize=1)
def get_ocr_engine(language: str = "en"):
    try:
        from paddleocr import PaddleOCR
    except ImportError as exc:
        raise OCRProcessingError(
            "PaddleOCR is not installed. Install the dependencies in requirements.txt."
        ) from exc

    try:
        return PaddleOCR(
            lang=language,
            use_doc_orientation_classify=True,
            use_doc_unwarping=False,
            use_textline_orientation=True,
        )
    except TypeError:
        return PaddleOCR(lang=language, use_angle_cls=True)
    except Exception as exc:
        LOGGER.exception("Could not initialize PaddleOCR")
        raise OCRProcessingError("PaddleOCR could not be initialized.") from exc


class InvoiceOCR:
    def __init__(self, engine: Any | None = None, language: str = "en"):
        self.engine = engine
        self.language = language

    def process(self, document_path: Path) -> OCRResult:
        engine = self.engine or get_ocr_engine(self.language)
        extension = document_path.suffix.lower()
        raw_pages = []
        pages = []

        try:
            if extension == ".pdf":
                import pymupdf

                with pymupdf.open(document_path) as document:
                    with tempfile.TemporaryDirectory(
                        prefix="invoice-ocr-"
                    ) as temporary_directory:
                        for page_index, source_page in enumerate(document):
                            pixmap = source_page.get_pixmap(
                                matrix=pymupdf.Matrix(2, 2),
                                alpha=False,
                            )
                            image_path = Path(temporary_directory) / (
                                f"page-{page_index + 1}.png"
                            )
                            pixmap.save(image_path)
                            page, raw = _recognize(
                                engine,
                                str(image_path),
                                page_index + 1,
                            )
                            pages.append(page)
                            raw_pages.append(raw)
            elif extension in {".png", ".jpg", ".jpeg"}:
                page, raw = _recognize(engine, str(document_path), 1)
                pages.append(page)
                raw_pages.append(raw)
            else:
                raise OCRProcessingError("Unsupported invoice file type.")
        except OCRProcessingError:
            raise
        except Exception as exc:
            LOGGER.exception("OCR failed for document %s", document_path.name)
            raise OCRProcessingError(
                "OCR could not read this document. It has been saved for manual review."
            ) from exc

        text = "\n\n".join(
            f"--- Page {page.page_number} ---\n{page.text}"
            for page in pages
        )
        raw_output = {
            "engine": "PaddleOCR",
            "pages": [
                {
                    "page_number": page.page_number,
                    "regions": page.regions,
                    "raw": raw,
                }
                for page, raw in zip(pages, raw_pages)
            ],
        }
        return OCRResult(text=text, pages=pages, raw_output=_jsonable(raw_output))


def serialize_ocr_result(result: OCRResult) -> str:
    return json.dumps(
        {
            "text": result.text,
            "average_confidence": result.average_confidence,
            **result.raw_output,
        },
        ensure_ascii=False,
        allow_nan=False,
    )
