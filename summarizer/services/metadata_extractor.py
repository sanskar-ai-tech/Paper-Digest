"""Extract paper metadata from PDF layout and first-page text."""
import re
from typing import Dict, List, Optional, Tuple

TITLE_EXCLUSIONS = (
    "abstract", "doi", "arxiv", "copyright", "proceedings of", "journal of",
    "transactions on", "conference on", "volume ", "vol. ", "issn", "www.",
)
AFFILIATION_TERMS = (
    "university", "department", "institute", "laboratory", "college",
    "school of", "research center", "research centre", "faculty of",
    "email", "http", "www.", "@", "corresponding author",
)
AUTHOR_LINE_EXCLUSIONS = (
    "we propose", "we present", "this paper", "this work", "in this",
    "abstract", "introduction", "keywords", "received", "accepted",
)
SECTION_HEADINGS = {
    "abstract", "introduction", "background", "related work", "literature review",
    "methodology", "methods", "experiments", "experimental setup", "results",
    "discussion", "limitations", "future work", "conclusion", "references",
}


def _character_lines(page: Dict) -> List[Dict]:
    """Group PDF characters into physical lines while retaining font and position."""
    chars = page.get("chars") or []
    if not chars:
        return []
    rows = []
    for char in sorted(chars, key=lambda item: (item.get("top", 0), item.get("x0", 0))):
        if not char.get("text", "").strip():
            continue
        top = float(char.get("top", 0))
        if not rows or abs(rows[-1]["top"] - top) > 2.5:
            rows.append({"top": top, "chars": [char]})
        else:
            rows[-1]["chars"].append(char)
    lines = []
    for row in rows:
        row_chars = sorted(row["chars"], key=lambda item: item.get("x0", 0))
        parts = []
        previous_end = None
        for char in row_chars:
            if previous_end is not None:
                gap = float(char.get("x0", 0)) - previous_end
                size = float(char.get("size", 0))
                if gap > max(1.2, size * 0.18):
                    parts.append(" ")
            parts.append(char.get("text", ""))
            previous_end = float(char.get("x1", char.get("x0", 0)))
        text = "".join(parts)
        sizes = [float(char.get("size", 0)) for char in row_chars if char.get("size")]
        lines.append({
            "text": re.sub(r"\s+", " ", text).strip(),
            "top": row["top"],
            "size": sum(sizes) / len(sizes) if sizes else 0.0,
        })
    return [line for line in lines if line["text"]]


def _is_title_candidate(text: str) -> bool:
    lowered = text.lower()
    if not 8 <= len(text) <= 200:
        return False
    if any(marker in lowered for marker in TITLE_EXCLUSIONS):
        return False
    if re.fullmatch(r"[\W\d_]+", text) or re.search(r"\b(?:19|20)\d{2}\b", text):
        return False
    if re.match(r"^(?:\d+(?:\.\d+)*\s+)?(?:introduction|methodology|methods|results|conclusion)\b", lowered):
        return False
    return True


def _find_abstract_index(lines: List[Dict]) -> Optional[int]:
    for index, line in enumerate(lines):
        if re.match(r"^\s*abstract(?:\s*[:—-]|\s*$)", line["text"], re.IGNORECASE):
            return index
    return None


def _layout_title(lines: List[Dict], page_height: float) -> Tuple[str, Optional[int]]:
    """Choose the largest meaningful title line near the top of page one."""
    abstract_index = _find_abstract_index(lines)
    front_lines = lines[:abstract_index] if abstract_index is not None else lines[:20]
    candidates = [
        (index, line) for index, line in enumerate(front_lines)
        if line["top"] <= page_height * 0.48 and _is_title_candidate(line["text"])
    ]
    if not candidates:
        return "", None
    sized = [(index, line) for index, line in candidates if line["size"] > 0]
    if sized:
        selected_index, selected = max(
            sized,
            key=lambda item: (item[1]["size"], -item[1]["top"], min(len(item[1]["text"]), 120)),
        )
        title_lines = [selected]
        for index, line in sized:
            if index == selected_index or abs(index - selected_index) != 1:
                continue
            previous = front_lines[min(index, selected_index)]
            following = front_lines[max(index, selected_index)]
            vertical_gap = following["top"] - previous["top"]
            if (line["size"] >= selected["size"] * 0.88
                    and vertical_gap <= selected["size"] * 1.8):
                title_lines.append(line)
        title_lines.sort(key=lambda line: line["top"])
        return " ".join(line["text"] for line in title_lines), selected_index
    selected_index, selected = candidates[0]
    return selected["text"], selected_index


def _is_author_line(text: str) -> bool:
    lowered = text.lower()
    if not 3 <= len(text) <= 180 or any(term in lowered for term in AFFILIATION_TERMS):
        return False
    if any(phrase in lowered for phrase in AUTHOR_LINE_EXCLUSIONS):
        return False
    if re.search(r"\b(?:19|20)\d{2}\b|\d{5,}", text):
        return False
    if re.search(r"[.!?]", text):
        return False
    words = re.findall(r"[A-Za-z][A-Za-z'’-]*", text)
    return 2 <= len(words) <= 18


def _extract_authors(lines: List[Dict], title_index: Optional[int], abstract_index: Optional[int]) -> str:
    """Return plausible author lines between the title and abstract only."""
    if title_index is None:
        return ""
    end = abstract_index if abstract_index is not None else min(len(lines), title_index + 8)
    author_lines = []
    for line in lines[title_index + 1:end]:
        text = line["text"].strip()
        heading = re.sub(r"^\d+(?:\.\d+)*\s*", "", text).strip().lower()
        if (re.match(r"^\d+(?:\.\d+)*\s+\S", text)
                or heading in SECTION_HEADINGS
                or (text.isupper() and len(text) > 3)):
            break
        if _is_author_line(text):
            author_lines.append(text)
    if not author_lines:
        return ""
    return ", ".join(author_lines[:3])


def _fallback_lines(cleaned: Dict) -> List[Dict]:
    first_page = cleaned["pages"][0]["text"] if cleaned.get("pages") else ""
    return [{"text": re.sub(r"\s+", " ", line).strip(), "top": index, "size": 0.0}
            for index, line in enumerate(first_page.splitlines()) if line.strip()]


def extract_metadata(extraction: Dict, cleaned: Dict) -> Dict[str, object]:
    """Extract title, authors and publication year without inventing metadata."""
    page = extraction.get("pages", [{}])[0] if extraction.get("pages") else {}
    lines = _character_lines(page)
    page_height = float(page.get("height") or 792)
    layout_title, title_index = _layout_title(lines, page_height)
    if not lines:
        lines = _fallback_lines(cleaned)
        layout_title, title_index = _layout_title(lines, max(1, len(lines)))
    title = layout_title
    abstract_index = _find_abstract_index(lines)
    if not title:
        page_text = page.get("text", "")
        fallback_cleaned = {"pages": [{"text": page_text}]} if page_text else cleaned
        lines = _fallback_lines(fallback_cleaned)
        abstract_index = _find_abstract_index(lines)
        front_lines = lines[:abstract_index] if abstract_index is not None else lines[:12]
        for index, line in enumerate(front_lines):
            if _is_title_candidate(line["text"]):
                title = line["text"]
                title_index = index
                break

    authors = _extract_authors(lines, title_index, abstract_index)
    front_matter_end = abstract_index if abstract_index is not None else min(len(lines), 20)
    front_matter = "\n".join(line["text"] for line in lines[:front_matter_end])
    years = re.findall(r"\b(199\d|20[0-2]\d|2030)\b", front_matter)
    year = int(years[0]) if years else None
    return {
        "title": title,
        "authors": authors,
        "publication_year": year,
    }
