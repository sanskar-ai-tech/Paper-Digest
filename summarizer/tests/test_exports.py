from io import BytesIO
from types import SimpleNamespace

import pdfplumber

from summarizer.exports import download_summary, summary_text


def _summary():
    return SimpleNamespace(
        paper=SimpleNamespace(title="Research paper"),
        tldr="An extractive summary.",
        problem="",
        method="",
        dataset_setup="",
        results="",
        limitations="",
        conclusion="",
        keywords=[],
    )


def test_export_headings_use_quick_summary_for_all_formats():
    summary = _summary()

    assert "Quick Summary" in summary_text(summary)
    assert "TL;DR" not in summary_text(summary)
    assert "Quick Summary" in download_summary(summary, "txt").content.decode()
    assert "Quick Summary" in download_summary(summary, "markdown").content.decode()
    pdf_response = download_summary(summary, "pdf")
    with pdfplumber.open(BytesIO(pdf_response.content)) as document:
        pdf_text = "\n".join(page.extract_text() or "" for page in document.pages)
    assert "Quick Summary" in pdf_text

