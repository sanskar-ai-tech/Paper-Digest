"""Text cleaning and paragraph reconstruction."""
import re
import unicodedata
from typing import Dict, List

def _normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = text.translate(str.maketrans({"ﬁ": "fi", "ﬂ": "fl"}))
    text = re.sub(r"(?<=\w)-\n(?=\w)", "", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return text

def clean_text(extraction: Dict) -> Dict:
    """Clean extracted pages and return cleaned pages plus combined text."""
    pages = []
    line_counts = {}
    raw_pages = [p["text"] for p in extraction.get("pages", [])]
    for text in raw_pages:
        for line in _normalise(text).splitlines():
            key = re.sub(r"\s+", " ", line).strip().lower()
            if key:
                line_counts[key] = line_counts.get(key, 0) + 1
    threshold = max(2, int(len(raw_pages) * 0.40))
    repeated = {line for line, count in line_counts.items() if count >= threshold}
    for page_number, page in enumerate(raw_pages, 1):
        text = _normalise(page)
        kept = []
        in_refs = False
        for line in text.splitlines():
            stripped = line.strip()
            lower = stripped.lower()
            key = re.sub(r"\s+", " ", lower)
            if not stripped:
                if kept and kept[-1] != "":
                    kept.append("")
                continue
            if key in repeated or re.fullmatch(r"(?i)(?:page\s*)?\d{1,4}", stripped):
                continue
            if re.match(r"(?i)^(arxiv|doi)\b", stripped):
                continue
            if re.match(r"(?i)^(references|bibliography)\s*$", stripped):
                in_refs = True
                continue
            if in_refs:
                continue
            if re.match(r"(?i)^acknowledg(e)?ments?\b", stripped):
                continue
            if re.match(r"(?i)^((figure|fig\.|table)\s+\w)", stripped):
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
        heading_re = re.compile(r"^(?:\d+(?:\.\d+)*\s+)?[A-Z][A-Za-z0-9 &/-]{1,55}$")
        for line in kept:
            if not line:
                if paragraph:
                    paragraphs.append(" ".join(paragraph))
                    paragraph = []
            elif heading_re.match(line) and len(line.split()) <= 10:
                if paragraph:
                    paragraphs.append(" ".join(paragraph))
                    paragraph = []
                paragraphs.append(line)
            else:
                paragraph.append(line)
        if paragraph:
            paragraphs.append(" ".join(paragraph))
        clean = "\n\n".join(p for p in paragraphs if p)
        pages.append({"page_number": page_number, "text": clean})
    return {"pages": pages, "text": "\n\n".join(p["text"] for p in pages)}
