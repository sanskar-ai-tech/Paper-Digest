from summarizer.services.text_cleaner import clean_text


def test_references_remain_excluded_across_pages_until_appendix():
    cleaned = clean_text({"pages": [
        {"text": "1 Introduction\nUseful source text before references.\nReferences\n[1] First citation"},
        {"text": "[2] Second citation\nMore bibliographic details"},
        {"text": "Appendix A\nAdditional source material belongs in the appendix."},
    ]})

    assert "First citation" not in cleaned["text"]
    assert "Second citation" not in cleaned["text"]
    assert "Additional source material belongs in the appendix." in cleaned["text"]


def test_only_caption_lines_are_removed():
    cleaned = clean_text({"pages": [{
        "text": (
            "Table 1 shows that the proposed method performs well.\n"
            "Figure 2 illustrates the data flow clearly.\n"
            "Table 3: Ablation study results\n"
            "Figure 4. Model architecture"
        ),
    }]})

    assert "Table 1 shows that the proposed method performs well." in cleaned["text"]
    assert "Figure 2 illustrates the data flow clearly." in cleaned["text"]
    assert "Ablation study results" not in cleaned["text"]
    assert "Model architecture" not in cleaned["text"]


def test_short_body_lines_are_not_treated_as_headings():
    cleaned = clean_text({"pages": [{
        "text": (
            "The proposed model performs well.\n"
            "It generalizes across several datasets."
        ),
    }]})

    assert cleaned["text"] == (
        "The proposed model performs well. It generalizes across several datasets."
    )


def test_repeated_middle_lines_are_not_removed_as_headers():
    repeated = "This ordinary sentence appears on both pages."
    cleaned = clean_text({"pages": [
        {"text": f"First page begins.\n{repeated}\nFirst page ends."},
        {"text": f"Second page begins.\n{repeated}\nSecond page ends."},
    ]})

    assert cleaned["text"].count(repeated) == 2


def test_repeated_page_margins_are_removed():
    cleaned = clean_text({"pages": [
        {"text": "Running Paper Header\nFirst page content."},
        {"text": "Running Paper Header\nSecond page content."},
    ]})

    assert "Running Paper Header" not in cleaned["text"]
