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
    key = re.sub(r"^\d+(?:\.\d+)*\s*", "", heading).strip().lower()
    key = re.sub(r"[:.\-]+$", "", key).strip()
    return SYNONYMS.get(key, "Other")

def detect_sections(cleaned: Dict) -> List[Dict]:
    """Detect headings and split text into ordered canonical sections."""
    text = cleaned["text"]
    lines = text.splitlines()
    headings = []
    known = set(SYNONYMS)
    heading_re = re.compile(r"^(?:\d+(?:\.\d+)*\s+)?([A-Za-z][A-Za-z0-9 &/\-]{1,55})\s*$")
    for index, line in enumerate(lines):
        if "\n" in line:
            continue
        stripped = re.sub(r"\s+", " ", line).strip()
        if not stripped or len(stripped) > 70 or stripped.endswith("."):
            continue
        base = re.sub(r"^\d+(?:\.\d+)*\s*", "", stripped).strip().lower()
        numbered = bool(re.match(r"^\d+(?:\.\d+)*\s+\S", stripped))
        uppercase = bool(re.match(r"^[A-Z][A-Z0-9 &/\-]{2,55}$", stripped))
        known_heading = base in known
        if (numbered or uppercase or known_heading) and heading_re.match(stripped):
            headings.append((index, stripped))
    if len(headings) < 2:
        return _fallback_sections(text)
    sections = []
    for i, (start, heading) in enumerate(headings):
        end = headings[i + 1][0] if i + 1 < len(headings) else len(lines)
        body = "\n".join(lines[start + 1:end]).strip()
        if not body:
            continue
        canonical = map_section_name(heading)
        sections.append({
            "canonical_name": canonical,
            "original_heading": heading,
            "text": body,
            "order": len(sections),
            "word_count": len(body.split()),
            "source_information": {"heading_line": start},
        })
    if not sections:
        return _fallback_sections(text)
    return sections

def _fallback_sections(text: str) -> List[Dict]:
    """Split text into position-based zones when headings cannot be found."""
    if not text.strip():
        return []
    words = text.split()
    splits = [(0, 0.10), (0.10, 0.25), (0.25, 0.70), (0.70, 0.90), (0.90, 1.0)]
    names = ["Introduction", "Related Work", "Methodology", "Results", "Conclusion"]
    sections = []
    for order, ((start_ratio, end_ratio), name) in enumerate(zip(splits, names)):
        start = int(len(words) * start_ratio)
        end = max(start + 1, int(len(words) * end_ratio))
        body = " ".join(words[start:end]).strip()
        if body:
            sections.append({
                "canonical_name": name,
                "original_heading": name,
                "text": body,
                "order": len(sections),
                "word_count": len(body.split()),
                "source_information": {"fallback": True},
            })
    return sections
