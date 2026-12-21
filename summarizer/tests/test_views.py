import pytest
from unittest.mock import patch
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from summarizer.models import Paper

@pytest.mark.django_db
def test_home(client):
    response = client.get(reverse("summarizer:home"))
    assert response.status_code == 200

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
