from django.core.management.base import BaseCommand, CommandError
from django.core.files import File
from pathlib import Path
from summarizer.models import Paper
from summarizer.services.pipeline import run_pipeline

class Command(BaseCommand):
    help = "Create a PaperDigest record and summarize a PDF."

    def add_arguments(self, parser):
        parser.add_argument("pdf", type=str)
        parser.add_argument("--length", choices=["short", "medium", "detailed"], default="medium")

    def handle(self, *args, **options):
        pdf_path = Path(options["pdf"]).resolve()
        if not pdf_path.exists() or pdf_path.suffix.lower() != ".pdf":
            raise CommandError("A valid PDF path is required.")
        with pdf_path.open("rb") as source:
            paper = Paper(
                title=pdf_path.stem,
                original_filename=pdf_path.name,
                status="PENDING",
            )
            paper.pdf_file.save(pdf_path.name, File(source), save=True)
        length = options["length"].upper()
        paper = run_pipeline(paper.id, length)
        if paper.status == "FAILED":
            raise CommandError(paper.error_message)
        summary = paper.summary
        self.stdout.write(self.style.SUCCESS("Summary generated successfully"))
        self.stdout.write(f"Title: {paper.title}")
        self.stdout.write(f"Processing time: {summary.processing_time:.2f} seconds")
        self.stdout.write("\nQuick Summary\n" + summary.tldr)
