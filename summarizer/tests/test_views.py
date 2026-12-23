import pytest
import re
from unittest.mock import patch
from django.conf import settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from summarizer.models import Paper, Section, Summary, SummarySentence

@pytest.mark.django_db
def test_home(client):
    response = client.get(reverse("summarizer:home"))
    assert response.status_code == 200


@pytest.mark.django_db
def test_home_theme_upload_area_and_summary_length_control(client):
    response = client.get(reverse("summarizer:home"))
    html = response.content.decode()

    assert 'data-theme="light" data-bs-theme="light"' in html
    assert "Browse PDF" not in html
    assert 'class="form-select"' in html
    assert 'role="button"' in html
    assert f'data-max-upload-size="{settings.MAX_UPLOAD_SIZE}"' in html
    assert 'id="selected-file-card"' in html
    assert 'id="remove-file"' in html
    assert 'id="upload-progress"' in html


@pytest.mark.django_db
def test_result_outline_uses_original_headings_and_nests_subsections(client):
    paper = Paper.objects.create(
        title="Outline paper",
        original_filename="outline.pdf",
        status="DONE",
    )
    Summary.objects.create(
        paper=paper,
        tldr="Summary.",
        problem="",
        method="",
        dataset_setup="",
        results="",
        limitations="",
        conclusion="",
        summary_length_setting="MEDIUM",
    )
    for order, (name, heading) in enumerate([
        ("Introduction", "1 Introduction"),
        ("Introduction", "1.1 Motivation"),
        ("Other", "1.1.1 Encoder"),
        ("Results", "2 Results"),
    ]):
        Section.objects.create(
            paper=paper,
            name=name,
            original_heading=heading,
            order=order,
            text="Source section text.",
            word_count=3,
        )

    response = client.get(reverse("summarizer:result", args=[paper.id]))
    html = response.content.decode()
    outline = re.search(
        r'<nav class="section-nav"[^>]*>(.*?)</nav>', html, re.DOTALL
    ).group(1)

    assert "1 Introduction" in outline
    assert "1.1 Motivation" in outline
    assert "1.1.1 Encoder" in outline
    assert "2 Results" in outline
    assert "section-nav nested" in outline
    assert ">Other</a>" not in outline

@pytest.mark.django_db
def test_invalid_pdf(client):
    response = client.post(reverse("summarizer:upload"), {
        "summary_length": "MEDIUM",
        "pdf_file": SimpleUploadedFile("test.txt", b"hello", content_type="text/plain"),
    })
    assert response.status_code == 400

@pytest.mark.django_db
def test_home_does_not_mark_a_live_job_as_interrupted(client):
    client.get(reverse("summarizer:home"))
    paper = Paper.objects.create(
        title="Active research paper",
        original_filename="active.pdf",
        pdf_file=SimpleUploadedFile("active.pdf", b"%PDF-1.4 test"),
        status="PROCESSING",
        progress_percent=45,
        current_step="Preprocessing sentences",
    )

    response = client.get(reverse("summarizer:home"))
    paper.refresh_from_db()

    assert response.status_code == 200
    assert paper.status == "PROCESSING"
    assert paper.progress_percent == 45


@pytest.mark.django_db
def test_processing_page_renders_checklist_elapsed_timer_and_retry(client):
    paper = Paper.objects.create(
        title="Failed paper",
        original_filename="failed.pdf",
        status="FAILED",
        current_step="Extracting PDF",
        error_message="The PDF could not be read.",
    )

    response = client.get(reverse("summarizer:processing", args=[paper.id]))
    html = response.content.decode()

    assert response.status_code == 200
    assert 'data-step="Extracting PDF"' in html
    assert "Elapsed time" in html
    assert "The PDF could not be read." in html
    assert 'id="retry-processing"' in html
    assert reverse("summarizer:reprocess", args=[paper.id]) in html
    assert 'name="csrfmiddlewaretoken"' in html

@pytest.mark.django_db
def test_reprocess_requeues_existing_pdf(client):
    paper = Paper.objects.create(
        title="old-filename",
        original_filename="old-filename.pdf",
        pdf_file=SimpleUploadedFile("old-filename.pdf", b"%PDF-1.4 test"),
        status="FAILED",
    )

    with patch("summarizer.views.submit_paper", return_value=True) as submit:
        response = client.post(reverse("summarizer:reprocess", args=[paper.id]))

    paper.refresh_from_db()
    assert response.status_code == 302
    assert paper.status == "PROCESSING"
    submit.assert_called_once_with(paper.id, "MEDIUM")


@pytest.mark.django_db
def test_result_uses_percentage_scale_for_rouge_progress_bars(client):
    paper = Paper.objects.create(
        title="Offline paper",
        original_filename="offline.pdf",
        pdf_file=SimpleUploadedFile("offline.pdf", b"%PDF-1.4 test"),
        status="DONE",
        raw_text="A source sentence with enough words to display accurately.",
    )
    Section.objects.create(
        paper=paper,
        name="Introduction",
        order=0,
        text=paper.raw_text,
        word_count=10,
        source_start=0,
    )
    Summary.objects.create(
        paper=paper,
        tldr="A concise summary.",
        problem="",
        method="",
        dataset_setup="",
        results="",
        limitations="",
        conclusion="",
        keywords=["source", "sentence"],
        rouge_1={"precision": 0.25, "recall": 0.25, "f1": 0.25},
        rouge_2={"precision": 0.5, "recall": 0.5, "f1": 0.5},
        rouge_l={"precision": 0.75, "recall": 0.75, "f1": 0.75},
        summary_length_setting="MEDIUM",
    )
    SummarySentence.objects.create(
        summary=Summary.objects.get(paper=paper),
        section_name="Introduction",
        sentence_text=paper.raw_text,
        rank=1,
        original_position=0,
        char_start=0,
        char_end=len(paper.raw_text),
    )

    response = client.get(reverse("summarizer:result", args=[paper.id]))

    assert b'width:25.00%' in response.content
    assert b'width:50.00%' in response.content
    assert b'width:75.00%' in response.content
    assert b'data-source-start="0"' in response.content
    assert b'data-char-start="0"' in response.content
    assert b'data-char-end="58"' in response.content
    assert b'id="reading-progress"' in response.content
    assert b'id="back-to-top"' in response.content
    assert b'id="source-search-input"' in response.content
    assert b'aria-label="Previous source match"' in response.content
    assert b'data-keyword="source"' in response.content
    assert b'class="summary-card-toggle"' in response.content
    assert response.content.count(b"copy-summary-card") == 7
    assert b"confirm(" not in response.content
    assert b'id="delete-confirm-modal"' in response.content


@pytest.mark.django_db
def test_history_search_matches_authors_and_exposes_interactive_controls(client):
    paper = Paper.objects.create(
        title="Graph Methods",
        authors="Alice Researcher",
        original_filename="graph.pdf",
        status="DONE",
    )

    response = client.get(reverse("summarizer:history"), {"q": "Alice"})
    html = response.content.decode()

    assert response.status_code == 200
    assert paper.title in html
    assert 'id="history-search"' in html
    assert 'id="history-table-body"' in html
    assert 'data-sort="title"' in html
    assert 'data-sort="authors"' in html
    assert 'id="delete-confirm-modal"' in html
    assert "confirm(" not in html


@pytest.mark.django_db
def test_history_sort_can_order_by_title(client):
    Paper.objects.create(title="Zeta Study", original_filename="zeta.pdf", status="DONE")
    Paper.objects.create(title="Alpha Study", original_filename="alpha.pdf", status="DONE")

    response = client.get(reverse("summarizer:history"), {"sort": "title"})

    assert response.status_code == 200
    assert list(response.context["page_obj"].object_list.values_list("title", flat=True)) == [
        "Alpha Study",
        "Zeta Study",
    ]


@pytest.mark.django_db
def test_history_pagination_url_encodes_author_search(client):
    for index in range(11):
        Paper.objects.create(
            title=f"Research Paper {index}",
            authors="Research & NLP Group",
            original_filename=f"research-{index}.pdf",
            status="DONE",
        )

    response = client.get(
        reverse("summarizer:history"),
        {"q": "Research & NLP", "sort": "title"},
    )

    assert response.status_code == 200
    assert "q=Research+%26+NLP" in response.content.decode()
