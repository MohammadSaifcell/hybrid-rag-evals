import os
import shutil
from io import BytesIO
from pathlib import Path

import fitz
import pytesseract
from PIL import Image


# Supports Windows, Linux and Docker.
TESSERACT_CMD = (
    os.getenv("TESSERACT_CMD")
    or shutil.which("tesseract")
    or r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def extract_page_text(page: fitz.Page) -> tuple[str, str]:
    """Extract native PDF text, falling back to OCR when necessary."""
    native_text = page.get_text("text").strip()

    if len(native_text) >= 20:
        return native_text, "native"

    pixmap = page.get_pixmap(
        matrix=fitz.Matrix(2, 2),
        colorspace=fitz.csRGB,
        alpha=False,
    )

    image = Image.open(BytesIO(pixmap.tobytes("png")))

    ocr_text = pytesseract.image_to_string(
        image,
        lang="eng",
        config="--psm 3",
    ).strip()

    if ocr_text:
        return ocr_text, "ocr"

    return native_text, "native"


def extract_pdf_pages(pdf_bytes: bytes) -> list[dict]:
    """Extract every page and use OCR where native text is unavailable."""
    results = []

    with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text, method = extract_page_text(page)

            results.append({
                "page_number": page_number,
                "text": text,
                "method": method,
            })

    return results
