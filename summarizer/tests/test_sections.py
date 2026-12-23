import pytest
from summarizer.services.section_detector import map_section_name, detect_sections

def test_canonical_mapping():
    assert map_section_name("3 Experimental Results") == "Results"
    assert map_section_name("Literature Review") == "Related Work"

def test_numbered_and_fallback():
    detected = detect_sections({"text": "1 Introduction\nThis explains the problem.\n\n2 Methodology\nWe present a model.\n\n3 Conclusion\nThe study concludes."})
    assert detected


def test_unknown_subsections_inherit_parent_and_numbered_rows_are_ignored():
    detected = detect_sections({"text": (
        "3 Methodology\n"
        "We describe the main method in this section.\n"
        "3.1 Encoder\n"
        "The encoder maps inputs to representations for the model.\n"
        "3.2 Decoder\n"
        "The decoder produces predictions from those representations.\n"
        "0.1 0.2 0.3 0.4\n"
        "1 List entries describe data without ending in punctuation\n"
        "4 Results\n"
        "The results show consistent improvements over all baselines."
    )})

    assert [section["canonical_name"] for section in detected] == [
        "Methodology", "Methodology", "Methodology", "Results"
    ]
