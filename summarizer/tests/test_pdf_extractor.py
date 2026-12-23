from io import BytesIO

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from summarizer.services.metadata_extractor import extract_metadata
from summarizer.services.pdf_extractor import extract_pdf
from summarizer.services.text_cleaner import clean_text


def _academic_pdf():
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.setFont("Helvetica-Bold", 18)
    document.drawString(72, 730, "Offline Graph Neural Network Summarization")
    document.setFont("Helvetica", 11)
    document.drawString(72, 708, "Alice Researcher and Bob Scientist")
    lines = [
        "Abstract",
        "We propose a graph neural network for summarizing scientific documents offline.",
        "The method achieves 92 percent accuracy and outperforms existing baselines.",
        "1 Introduction",
        "Researchers face a challenge when existing systems require external APIs.",
        "This paper motivates a fully offline extractive approach for academic papers.",
        "2 Methodology",
        "We present a graph neural network that ranks sentences using manually computed features.",
        "The proposed approach combines TF-IDF similarity with TextRank and MMR.",
        "3 Experimental Setup",
        "The dataset contains training and testing papers from computer science conferences.",
        "We evaluate precision recall and F1 score against four baselines.",
        "4 Results",
        "The system achieves 92 percent accuracy and 88 percent F1 score.",
        "It outperforms the strongest baseline by 7 percent in ROUGE-L evaluation.",
        "5 Limitations",
        "Future work should address two-column layouts and handwritten scanned documents.",
        "6 Conclusion",
        "We conclude that offline extractive summarization is effective and practical.",
        "The proposed graph method provides a source-traceable summary for research papers.",
    ]
    y = 680
    for line in lines:
        document.drawString(72, y, line)
        y -= 23
    document.save()
    return buffer.getvalue()


def test_single_column_pdf_keeps_title_authors_and_reading_order(tmp_path):
    pdf_path = tmp_path / "paper.pdf"
    pdf_path.write_bytes(_academic_pdf())

    extracted = extract_pdf(str(pdf_path))
    cleaned = clean_text(extracted)
    metadata = extract_metadata(extracted, cleaned)
    page_text = extracted["pages"][0]["text"]

    assert extracted["extraction_success"] is True
    assert "Offline Graph Neural Network Summarization" in page_text
    assert "Alice Researcher and Bob Scientist" in page_text
    assert page_text.index("Alice Researcher") < page_text.index("Abstract")
    assert metadata["title"] == "Offline Graph Neural Network Summarization"
    assert metadata["authors"] == "Alice Researcher and Bob Scientist"


def test_missing_author_is_not_guessed(tmp_path):
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.setFont("Helvetica-Bold", 18)
    document.drawString(72, 730, "A Study of Offline Document Analysis")
    document.setFont("Helvetica", 11)
    document.drawString(72, 700, "Abstract")
    document.drawString(72, 680, "We present a robust document analysis method.")
    document.save()
    pdf_path = tmp_path / "no_author.pdf"
    pdf_path.write_bytes(buffer.getvalue())

    extracted = extract_pdf(str(pdf_path))
    metadata = extract_metadata(extracted, clean_text(extracted))

    assert metadata["title"] == "A Study of Offline Document Analysis"
    assert metadata["authors"] == ""


def test_two_column_pdf_keeps_column_reading_order(tmp_path):
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.setFont("Helvetica", 11)
    document.setFont("Helvetica-Bold", 20)
    document.drawString(150, 770, "Full Width Research Title Spanning Both Columns")
    document.setFont("Helvetica", 11)
    document.drawString(90, 750, "Table 1: Full width comparison across methods")
    for row in range(12):
        y = 740 - row * 24
        document.drawString(60, y, f"LEFTCOL-{row + 1} contains several words")
        document.drawString(330, y, f"RIGHTCOL-{row + 1} contains several words")
    document.save()
    pdf_path = tmp_path / "two_columns.pdf"
    pdf_path.write_bytes(buffer.getvalue())

    extracted = extract_pdf(str(pdf_path))
    text = extracted["pages"][0]["text"]

    assert extracted["extraction_success"] is True
    assert "Full Width Research Title Spanning Both Columns" in text
    assert "Table 1: Full width comparison across methods" in text
    assert text.index("LEFTCOL-1") < text.index("LEFTCOL-12")
    assert text.index("LEFTCOL-12") < text.index("RIGHTCOL-1")


def test_close_glyph_spacing_does_not_join_adjacent_words(tmp_path):
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.setFont("Helvetica", 11)
    document.drawString(72, 700, "We")
    next_word_x = 72 + stringWidth("We", "Helvetica", 11) + 1.5
    document.drawString(next_word_x, 700, "also modify the self-attention")
    document.save()
    pdf_path = tmp_path / "close_words.pdf"
    pdf_path.write_bytes(buffer.getvalue())

    extracted = extract_pdf(str(pdf_path))

    assert "We also modify the self-attention" in extracted["pages"][0]["text"]


def test_very_close_glyph_spacing_keeps_word_boundary(tmp_path):
    buffer = BytesIO()
    document = canvas.Canvas(buffer)
    document.setFont("Helvetica", 11)
    document.drawString(72, 700, "We")
    next_word_x = 72 + stringWidth("We", "Helvetica", 11) + 0.25
    document.drawString(next_word_x, 700, "also modify the self-attention")
    document.save()
    pdf_path = tmp_path / "very_close_words.pdf"
    pdf_path.write_bytes(buffer.getvalue())

    extracted = extract_pdf(str(pdf_path))

    assert "We also modify the self-attention" in extracted["pages"][0]["text"]
