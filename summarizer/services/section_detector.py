"""Research-paper section detection and canonical mapping."""
import re
from typing import Dict, List

SYNONYMS = {
    "abstract": "Abstract",
    "introduction": "Introduction", "background": "Introduction", "motivation": "Introduction",
    "related work": "Related Work", "literature review": "Related Work", "previous studies": "Related Work",
    "methodology": "Methodology", "methods": "Methodology", "approach": "Methodology", "model": "Methodology",
    "proposed method": "Methodology", "proposed system": "Methodology", "framework": "Methodology",
    "experiments": "Experiments", "dataset": "Experiments", "experimental setup": "Experiments",
    "implementation": "Experiments", "dataset and setup": "Experiments",
    "results": "Results", "evaluation": "Results", "analysis": "Results", "discussion": "Results",
    "experimental results": "Results",
    "limitations": "Limitations", "future work": "Limitations", "challenges": "Limitations",
    "conclusion": "Conclusion", "conclusions": "Conclusion", "final remarks": "Conclusion",
}

def map_section_name(heading: str) -> str:
    """Map a heading to a canonical section name."""
    key = re.sub(r"^\d+(?:\.\d+)*[.)]?\s*", "", heading).strip().lower()
    key = re.sub(r"[:.\-]+$", "", key).strip()
    return SYNONYMS.get(key, "Other")

def detect_sections(cleaned: Dict) -> List[Dict]:
    """Detect headings and split text into ordered canonical sections."""
    text = cleaned["text"]
    lines = text.splitlines()
    line_starts = []
    offset = 0
    for line in lines:
        line_starts.append(offset)
        offset += len(line) + 1
    headings = []
    known = set(SYNONYMS)
    heading_re = re.compile(
        r"^(?:\d+(?:\.\d+)*[.)]?\s+)?([A-Za-z][A-Za-z0-9 &/\-]{1,55})\s*$"
    )
    for index, line in enumerate(lines):
        stripped = re.sub(r"\s+", " ", line).strip()
        if not stripped or len(stripped) > 70 or stripped.endswith("."):
            continue
        base = re.sub(r"^\d+(?:\.\d+)*[.)]?\s*", "", stripped).strip().lower()
        number_match = re.match(r"^(\d+(?:\.\d+)*)[.)]?\s+\S", stripped)
        hierarchical = bool(number_match and "." in number_match.group(1))
        uppercase = bool(re.match(r"^[A-Z][A-Z0-9 &/\-]{2,55}$", stripped))
        known_heading = base in known
        if (known_heading or uppercase or hierarchical) and heading_re.match(stripped):
            headings.append((index, stripped, number_match.group(1) if number_match else None))
    if len(headings) < 2:
        return _fallback_sections(text)
    sections = []
    numbered_sections = {}
    for i, (start, heading, numbering) in enumerate(headings):
        body_start = line_starts[start] + len(lines[start])
        while body_start < len(text) and text[body_start].isspace():
            body_start += 1
        body_end = line_starts[headings[i + 1][0]] if i + 1 < len(headings) else len(text)
        while body_end > body_start and text[body_end - 1].isspace():
            body_end -= 1
        body = text[body_start:body_end]
        if not body:
            continue
        canonical = map_section_name(heading)
        if canonical == "Other" and numbering and "." in numbering:
            parent = numbering
            while "." in parent and canonical == "Other":
                parent = parent.rsplit(".", 1)[0]
                canonical = numbered_sections.get(parent, "Other")
        if numbering:
            numbered_sections[numbering] = canonical
        sections.append({
            "canonical_name": canonical,
            "original_heading": heading,
            "text": body,
            "order": len(sections),
            "word_count": len(body.split()),
            "source_information": {"heading_line": start, "char_start": body_start},
        })
    if not sections:
        return _fallback_sections(text)
    return sections

def _fallback_sections(text: str) -> List[Dict]:
    """Split text into position-based zones when headings cannot be found."""
    if not text.strip():
        return []
    words = list(re.finditer(r"\S+", text))
    if not words:
        return []
    splits = [(0, 0.10), (0.10, 0.25), (0.25, 0.70), (0.70, 0.90), (0.90, 1.0)]
    names = ["Introduction", "Related Work", "Methodology", "Results", "Conclusion"]
    sections = []
    for (start_ratio, end_ratio), name in zip(splits, names):
        start_index = min(len(words) - 1, int(len(words) * start_ratio))
        end_index = min(len(words), max(start_index + 1, int(len(words) * end_ratio)))
        start = words[start_index].start()
        end = words[end_index].start() if end_index < len(words) else len(text)
        body = text[start:end].strip()
        if body:
            sections.append({
                "canonical_name": name,
                "original_heading": name,
                "text": body,
                "order": len(sections),
                "word_count": len(body.split()),
                "source_information": {"fallback": True, "char_start": start},
            })
    return sections
