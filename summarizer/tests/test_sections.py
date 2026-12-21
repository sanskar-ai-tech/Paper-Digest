import pytest
from summarizer.services.section_detector import map_section_name, detect_sections

def test_canonical_mapping():
    assert map_section_name("3 Experimental Results") == "Results"
    assert map_section_name("Literature Review") == "Related Work"

def test_numbered_and_fallback():
    detected = detect_sections({"text": "1 Introduction\nThis explains the problem.\n\n2 Methodology\nWe present a model.\n\n3 Conclusion\nThe study concludes."})
    assert detected
