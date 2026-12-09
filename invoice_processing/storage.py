import io
import os
import re
import uuid
from pathlib import Path

import pymupdf
from PIL import Image, UnidentifiedImageError


ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
MAX_IMAGE_PIXELS = 40_000_000
MAX_RENDER_PIXELS = 40_000_000


class UploadValidationError(ValueError):
    """The uploaded document is invalid or exceeds configured limits."""


def validate_document(
    content: bytes,
    filename: str,
    max_size_bytes: int,
    max_pdf_pages: int = 50,
) -> int:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise UploadValidationError("Upload a PDF, PNG, JPG, or JPEG invoice.")
    if not content:
        raise UploadValidationError("The uploaded file is empty.")
    if len(content) > max_size_bytes:
        limit_mb = max_size_bytes / (1024 * 1024)
        raise UploadValidationError(
            f"The file exceeds the {limit_mb:g} MB upload limit."
        )

    if suffix == ".pdf":
        if b"%PDF-" not in content[:1024]:
            raise UploadValidationError("The file does not contain a valid PDF header.")
        try:
            with pymupdf.open(stream=content, filetype="pdf") as document:
                page_count = len(document)
                if page_count == 0:
                    raise UploadValidationError("The PDF has no pages.")
                if page_count > max_pdf_pages:
                    raise UploadValidationError(
                        f"The PDF exceeds the {max_pdf_pages}-page limit."
                    )
                for page in document:
                    rect = page.rect
                    if rect.width * 2 * rect.height * 2 > MAX_RENDER_PIXELS:
                        raise UploadValidationError(
                            "A PDF page is too large to process safely."
                        )
                return page_count
        except (
            pymupdf.FileDataError,
            pymupdf.EmptyFileError,
            RuntimeError,
        ) as exc:
            raise UploadValidationError("The uploaded PDF could not be opened.") from exc

    try:
        with Image.open(io.BytesIO(content)) as image:
            image_format = image.format
            width, height = image.size
            if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                raise UploadValidationError(
                    "The image dimensions exceed the supported processing limit."
                )
            expected_formats = {
                ".png": {"PNG"},
                ".jpg": {"JPEG"},
                ".jpeg": {"JPEG"},
            }
            if image_format not in expected_formats[suffix]:
                raise UploadValidationError(
                    "The file extension does not match the image format."
                )
            image.verify()
    except UploadValidationError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise UploadValidationError("The uploaded image could not be opened.") from exc
    return 1


class DocumentStorage:
    def __init__(
        self,
        root: Path,
        max_size_bytes: int,
        max_pdf_pages: int = 50,
    ):
        self.root = root
        self.max_size_bytes = max_size_bytes
        self.max_pdf_pages = max_pdf_pages
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name == "posix":
            self.root.chmod(0o700)

    def save(self, content: bytes, original_filename: str) -> tuple[str, int]:
        page_count = validate_document(
            content,
            original_filename,
            self.max_size_bytes,
            self.max_pdf_pages,
        )
        suffix = Path(original_filename).suffix.lower()
        stored_filename = f"{uuid.uuid4().hex}{suffix}"
        destination = self.resolve(stored_filename)
        descriptor = os.open(
            destination,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        try:
            with os.fdopen(descriptor, "wb") as file:
                file.write(content)
        except OSError:
            destination.unlink(missing_ok=True)
            raise
        return stored_filename, page_count

    def resolve(self, stored_filename: str) -> Path:
        candidate = Path(stored_filename)
        if (
            candidate.name != stored_filename
            or candidate.suffix.lower() not in ALLOWED_EXTENSIONS
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,255}", candidate.name)
        ):
            raise ValueError("Invalid stored document name.")
        return self.root / candidate.name

    def path_for(self, stored_filename: str) -> Path:
        path = self.resolve(stored_filename)
        if not path.is_file():
            raise FileNotFoundError(f"Stored document {stored_filename!r} is missing.")
        return path
