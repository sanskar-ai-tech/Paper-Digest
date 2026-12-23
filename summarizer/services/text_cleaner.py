"""Text cleaning and paragraph reconstruction."""
import re
import unicodedata
from typing import Dict


KNOWN_HEADINGS = {
    "abstract", "introduction", "background", "related work", "literature review",
    "previous studies", "methodology", "methods", "approach", "model",
    "proposed method", "proposed system", "framework", "experiments", "dataset",
    "experimental setup", "implementation", "dataset and setup", "results",
    "evaluation", "analysis", "discussion", "experimental results", "limitations",
    "future work", "challenges", "conclusion", "conclusions", "final remarks",
}


def _normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = text.translate(str.maketrans({"ﬁ": "fi", "ﬂ": "fl"}))
    text = re.sub(r"(?<=\w)-\n(?=\w)", "", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return text


def _is_heading(line: str) -> bool:
    """Recognize explicit paper headings without splitting ordinary body lines."""
    unnumbered = re.sub(r"^\d+(?:\.\d+)*[.)]?\s*", "", line).strip()
    normalized = re.sub(r"[:.\-]+$", "", unnumbered).strip().lower()
    if normalized in KNOWN_HEADINGS:
        return True
    if re.fullmatch(r"(?i)append(?:ix|ices)(?:\s+[A-Z0-9]+)?", line):
        return True
    return bool(
        re.match(r"^\d+\.\d+(?:\.\d+)*\s+[A-Z][A-Za-z0-9 &/-]{1,55}$", line)
        and len(line.split()) <= 8
    )


def clean_text(extraction: Dict) -> Dict:
    """Clean extracted pages and return cleaned pages plus combined text."""
    pages = []
    raw_pages = [p["text"] for p in extraction.get("pages", [])]
    margin_occurrences = {}
    page_lines = [_normalise(text).splitlines() for text in raw_pages]
    for page_number, lines in enumerate(page_lines, 1):
        margin_size = max(1, min(3, len(lines) // 5))
        for index, line in enumerate(lines):
            key = re.sub(r"\s+", " ", line).strip().lower()
            if key and (index < margin_size or index >= len(lines) - margin_size):
                margin_occurrences.setdefault(key, set()).add(page_number)
    repeated_margins = {
        line for line, page_numbers in margin_occurrences.items()
        if len(page_numbers) >= 2
    }
    references_ended = False
    combined_offset = 0
    for page_number, page in enumerate(raw_pages, 1):
        text = _normalise(page)
        kept = []
        lines = text.splitlines()
        margin_size = max(1, min(3, len(lines) // 5))
        for index, line in enumerate(lines):
            stripped = line.strip()
            lower = stripped.lower()
            key = re.sub(r"\s+", " ", lower)
            if not stripped:
                if kept and kept[-1] != "":
                    kept.append("")
                continue
            if (key in repeated_margins
                    and (index < margin_size or index >= len(lines) - margin_size)
                    or re.fullmatch(r"(?i)(?:page\s*)?\d{1,4}", stripped)):
                continue
            if re.match(r"(?i)^(arxiv|doi)\b", stripped):
                continue
            if re.match(r"(?i)^(references|bibliography)\s*$", stripped):
                references_ended = True
                continue
            if references_ended:
                if re.match(r"(?i)^append(?:ix|ices)\b", stripped):
                    references_ended = False
                else:
                    continue
            if re.match(r"(?i)^acknowledg(e)?ments?\b", stripped):
                continue
            if re.match(r"(?i)^(?:figure|fig\.|table)\s+\d+[.:—-]\s*\S", stripped):
                continue
            if re.match(r"^\s*\d+\s*$", stripped):
                continue
            if len(stripped) > 25:
                digit_ratio = sum(c.isdigit() for c in stripped) / len(stripped)
                if digit_ratio > 0.50:
                    continue
            cleaned = re.sub(r"\[\s*\d+(?:\s*[-,]\s*\d+\s*)*\]", "", stripped)
            cleaned = re.sub(r"\((?:[^()]*(?:et al\.|and)[^()]*)?,?\s*(19|20)\d{2}\)", "", cleaned)
            kept.append(re.sub(r"\s+", " ", cleaned).strip())
        paragraphs = []
        paragraph = []
        for line in kept:
            if not line:
                if paragraph:
                    paragraphs.append(" ".join(paragraph))
                    paragraph = []
            elif _is_heading(line):
                if paragraph:
                    paragraphs.append(" ".join(paragraph))
                    paragraph = []
                paragraphs.append(line)
            else:
                paragraph.append(line)
        if paragraph:
            paragraphs.append(" ".join(paragraph))
        clean = "\n\n".join(p for p in paragraphs if p)
        clean_start = combined_offset
        pages.append({
            "page_number": page_number,
            "text": clean,
            "char_start": clean_start,
            "char_end": clean_start + len(clean),
        })
        combined_offset = clean_start + len(clean) + 2
    combined_text = "\n\n".join(p["text"] for p in pages)
    return {"pages": pages, "text": combined_text}
