"""TXT, Markdown and ReportLab PDF export helpers."""
from io import BytesIO
from xml.sax.saxutils import escape
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

FIELDS = (
    ("Quick Summary", "tldr"),
    ("Problem and Motivation", "problem"),
    ("Proposed Method", "method"),
    ("Dataset and Experimental Setup", "dataset_setup"),
    ("Key Results", "results"),
    ("Limitations and Future Work", "limitations"),
    ("Conclusion", "conclusion"),
)

def summary_text(summary):
    lines = [summary.paper.title, "=" * len(summary.paper.title)]
    for label, field in FIELDS:
        lines.extend(["", label, getattr(summary, field)])
    lines.extend(["", "Keywords", ", ".join(summary.keywords)])
    return "\n".join(lines)

def download_summary(summary, export_format):
    text = summary_text(summary)
    safe_title = "".join(c for c in summary.paper.title if c.isalnum() or c in " -_").strip() or "paperdigest-summary"
    if export_format == "txt":
        response = HttpResponse(text, content_type="text/plain")
        response["Content-Disposition"] = f'attachment; filename="{safe_title}.txt"'
        return response
    if export_format == "markdown" or export_format == "md":
        markdown = f"# {summary.paper.title}\n\n"
        for label, field in FIELDS:
            markdown += f"## {label}\n\n{getattr(summary, field)}\n\n"
        markdown += "## Keywords\n\n" + ", ".join(summary.keywords) + "\n"
        response = HttpResponse(markdown, content_type="text/markdown")
        response["Content-Disposition"] = f'attachment; filename="{safe_title}.md"'
        return response
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                                 topMargin=18*mm, bottomMargin=18*mm)
    styles = getSampleStyleSheet()
    story = [Paragraph(escape(summary.paper.title), styles["Title"]), Spacer(1, 8)]
    for label, field in FIELDS:
        story.append(Paragraph(label, styles["Heading2"]))
        for block in getattr(summary, field).split("\n"):
            if block.strip():
                story.append(Paragraph(escape(block), styles["BodyText"]))
        story.append(Spacer(1, 5))
    story.append(Paragraph("Keywords", styles["Heading2"]))
    story.append(Paragraph(escape(", ".join(summary.keywords)), styles["BodyText"]))
    document.build(story)
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{safe_title}.pdf"'
    return response
