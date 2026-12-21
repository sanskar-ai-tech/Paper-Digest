"""Offline PDF extraction with conservative two-column detection."""
from pathlib import Path
from typing import Dict, List, Optional
import pdfplumber


def _column_boundary(words: List[Dict], page_width: float, page_height: float) -> Optional[float]:
    """Return a gutter boundary only when the page has a real vertical whitespace gap."""
    if not words or page_width <= 0 or page_height <= 0:
        return None
    page_left = min(word["x0"] for word in words)
    page_right = max(word["x1"] for word in words)
    content_width = page_right - page_left
    if content_width <= 0:
        return None

    row_count = 20
    first_top = min(word["top"] for word in words)
    last_top = max(word["top"] for word in words)
    top_span = max(1.0, last_top - first_top + 1)
    rows = [[] for _ in range(row_count)]
    for word in words:
        row_index = min(row_count - 1, int((word["top"] - first_top) / top_span * row_count))
        rows[row_index].append(word)
    active_rows = [row for row in rows if len(row) >= 6]
    if len(active_rows) < 8:
        return None

    bin_count = 80
    bin_width = content_width / bin_count
    candidates = []
    for center_bin in range(20, 61):
        gutter_left = page_left + (center_bin - 1) * bin_width
        gutter_right = page_left + (center_bin + 2) * bin_width
        supported_rows = 0
        for row in active_rows:
            left_count = sum(word["x1"] <= gutter_left for word in row)
            right_count = sum(word["x0"] >= gutter_right for word in row)
            crosses_gutter = any(
                word["x0"] < gutter_right and word["x1"] > gutter_left
                for word in row
            )
            if not crosses_gutter and left_count >= 2 and right_count >= 2:
                supported_rows += 1
        support = supported_rows / len(active_rows)
        if support >= 0.65:
            candidates.append((-support, abs(center_bin - bin_count / 2), center_bin))
    if not candidates:
        return None
    _, _, best_bin = min(candidates)
    return page_left + best_bin * bin_width


def _words_as_lines(words: List[Dict]) -> str:
    """Group positioned PDF words into readable text lines."""
    rows = []
    for word in sorted(words, key=lambda item: (item["top"], item["x0"])):
        if not rows or abs(rows[-1][0] - word["top"]) > 3:
            rows.append((word["top"], [word]))
        else:
            rows[-1][1].append(word)
    return "\n".join(
        " ".join(word["text"] for word in sorted(row, key=lambda item: item["x0"]))
        for _, row in rows
    )


def _extract_column_order(page) -> str:
    words = page.extract_words(x_tolerance=2, y_tolerance=3)
    if not words:
        return ""
    boundary = _column_boundary(words, page.width, page.height)
    if boundary is None:
        return page.extract_text(layout=False) or ""

    left_words = [word for word in words if word["x1"] < boundary]
    right_words = [word for word in words if word["x0"] > boundary]
    left_text = _words_as_lines(left_words)
    right_text = _words_as_lines(right_words)
    return "\n".join(part for part in (left_text, right_text) if part)


def extract_pdf(pdf_path: str) -> Dict:
    """Extract page text and basic source metadata from a PDF."""
    result = {"pages": [], "page_count": 0, "word_count": 0,
              "extraction_success": False, "is_scanned": False, "error_message": ""}
    path = Path(pdf_path)
    if not path.exists():
        result["error_message"] = "PDF file is unavailable."
        return result
    try:
        with pdfplumber.open(str(path)) as pdf:
            result["page_count"] = len(pdf.pages)
            for page_number, page in enumerate(pdf.pages, 1):
                text = _extract_column_order(page)
                if not text.strip():
                    text = page.extract_text() or ""
                result["pages"].append({"page_number": page_number, "text": text,
                                        "words": page.extract_words(),
                                        "chars": page.chars,
                                        "width": page.width,
                                        "height": page.height})
        total_words = sum(len((p["text"] or "").split()) for p in result["pages"])
        result["word_count"] = total_words
        result["is_scanned"] = total_words < 40
        result["extraction_success"] = not result["is_scanned"]
        if result["is_scanned"]:
            result["error_message"] = "Scanned or empty PDF text could not be extracted."
    except Exception as exc:
        result["error_message"] = f"PDF extraction failed: {exc.__class__.__name__}"
    return result
