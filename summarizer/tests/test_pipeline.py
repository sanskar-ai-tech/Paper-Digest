from io import BytesIO
import re

import pytest
from django.core.files.base import ContentFile
from django.test import override_settings
from django.urls import reverse
from reportlab.pdfgen import canvas

from summarizer.models import Paper, Section, Summary, SummarySentence
from summarizer.services.pipeline import run_pipeline


def _make_paper_pdf():
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.setFont("Helvetica-Bold", 18)
    document.drawString(72, 730, "Offline Graph Neural Network Summarization")
    document.setFont("Helvetica", 11)
    document.drawString(72, 708, "Alice Researcher and Bob Scientist")
    lines = [
        ("Abstract", "heading"),
        ("We propose a graph neural network for summarizing scientific documents offline.", "body"),
        ("The method achieves 92 percent accuracy and outperforms existing baselines.", "body"),
        ("1 Introduction", "heading"),
        ("Researchers face a challenge when existing systems require external APIs.", "body"),
        ("This paper motivates a fully offline extractive approach for academic papers.", "body"),
        ("2 Methodology", "heading"),
        ("We present a graph neural network that ranks sentences using manually computed features.", "body"),
        ("The proposed approach combines TF-IDF similarity with TextRank and MMR.", "body"),
        ("3 Experimental Setup", "heading"),
        ("The dataset contains training and testing papers from computer science conferences.", "body"),
        ("We evaluate precision recall and F1 score against four baselines.", "body"),
        ("4 Results", "heading"),
        ("The system achieves 92 percent accuracy and 88 percent F1 score.", "body"),
        ("It outperforms the strongest baseline by 7 percent in ROUGE-L evaluation.", "body"),
        ("5 Limitations", "heading"),
        ("Future work should address two-column layouts and handwritten scanned documents.", "body"),
        ("6 Conclusion", "heading"),
        ("We conclude that offline extractive summarization is effective and practical.", "body"),
        ("The proposed graph method provides a source-traceable summary for research papers.", "body"),
    ]
    y = 680
    for text, _ in lines:
        document.drawString(72, y, text)
        y -= 23
    document.save()
    return buffer.getvalue()


@pytest.mark.django_db
def test_pipeline_persists_metadata_and_complete_summary(client, tmp_path):
    with override_settings(MEDIA_ROOT=tmp_path):
        paper = Paper.objects.create(
            original_filename="local-fallback-name.pdf",
            title="local-fallback-name",
        )
        paper.pdf_file.save("uploaded-paper.pdf", ContentFile(_make_paper_pdf()), save=True)

        processed = run_pipeline(paper.id, "MEDIUM")

        assert processed.status == "DONE", processed.error_message
        assert processed.title == "Offline Graph Neural Network Summarization"
        assert processed.authors == "Alice Researcher and Bob Scientist"
        assert processed.page_count == 1
        assert processed.word_count > 40
        assert Section.objects.filter(paper=processed).count() >= 5
        summary = Summary.objects.get(paper=processed)
        assert summary.tldr
        assert summary.rouge_1 is not None
        stored_sentences = SummarySentence.objects.filter(summary=summary)
        assert stored_sentences.exists()
        for sentence in stored_sentences:
            assert sentence.char_start is not None
            assert sentence.char_end is not None
            source = processed.raw_text[sentence.char_start:sentence.char_end]
            assert re.sub(r"\s+", " ", source).strip() == sentence.sentence_text
        response = client.get(reverse("summarizer:result", args=[processed.id]))
        assert response.status_code == 200
        assert b"Offline Graph Neural Network Summarization" in response.content
        assert b"Alice Researcher and Bob Scientist" in response.content
        assert b"Quick Summary" in response.content
        assert b"TL;DR" not in response.content


@pytest.mark.django_db
def test_pipeline_failure_preserves_the_stage_for_processing_checklist():
    paper = Paper.objects.create(
        original_filename="missing.pdf",
        title="Missing PDF",
        status="PENDING",
    )

    processed = run_pipeline(paper.id)

    assert processed.status == "FAILED"
    assert processed.current_step == "Initializing"
