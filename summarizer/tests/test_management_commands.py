from io import StringIO

import pytest
from django.core.management import call_command
from django.test import override_settings
from unittest.mock import patch

from summarizer.models import Paper, Summary


@pytest.mark.django_db
def test_summarize_pdf_command_uses_quick_summary_label(tmp_path):
    pdf_path = tmp_path / "research.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 test")
    paper = Paper.objects.create(
        title="Research paper",
        original_filename="research.pdf",
        status="DONE",
    )
    Summary.objects.create(
        paper=paper,
        tldr="An extractive summary.",
        problem="",
        method="",
        dataset_setup="",
        results="",
        limitations="",
        conclusion="",
        summary_length_setting="MEDIUM",
    )
    output = StringIO()

    with override_settings(MEDIA_ROOT=tmp_path):
        with patch(
            "summarizer.management.commands.summarize_pdf.run_pipeline",
            return_value=paper,
        ):
            call_command(
                "summarize_pdf", str(pdf_path), stdout=output, no_color=True
            )

    assert "Quick Summary" in output.getvalue()
    assert "TL;DR" not in output.getvalue()
