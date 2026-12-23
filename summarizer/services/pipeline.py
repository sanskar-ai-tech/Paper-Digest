"""End-to-end orchestrator for the offline summarization pipeline."""
import logging
from pathlib import Path
import time
from django.db import transaction, close_old_connections
from django.conf import settings

from ..models import Paper, Section, Summary, SummarySentence
from .pdf_extractor import extract_pdf
from .text_cleaner import clean_text
from .metadata_extractor import extract_metadata
from .section_detector import detect_sections
from .preprocessor import preprocess_sections
from .tfidf import build_sentence_vectors
from .textrank import build_similarity_graph, pagerank
from .sentence_scorer import score_sentences
from .keyword_extractor import extract_keywords
from .structured_builder import build_structured_summary
from .evaluation import calculate_rouge

logger = logging.getLogger(__name__)

def _update(paper, percent, step):
    paper.progress_percent = percent
    paper.current_step = step
    paper.save(update_fields=["progress_percent", "current_step"])

def run_pipeline(paper_id, length="MEDIUM"):
    """Run every pipeline stage and persist idempotent output records."""
    close_old_connections()
    started = time.monotonic()
    paper = Paper.objects.get(pk=paper_id)
    paper.status = "PROCESSING"
    paper.error_message = ""
    paper.save(update_fields=["status", "error_message"])
    try:
        _update(paper, 5, "Initializing")
        if not paper.pdf_file:
            raise ValueError("No PDF file is attached.")
        pdf_path = paper.pdf_file.path
        _update(paper, 15, "Extracting PDF")
        extracted = extract_pdf(pdf_path)
        if not extracted["extraction_success"]:
            raise ValueError(extracted["error_message"] or "PDF text extraction failed.")
        _update(paper, 25, "Cleaning document")
        cleaned = clean_text(extracted)
        _update(paper, 35, "Extracting metadata and detecting sections")
        metadata = extract_metadata(extracted, cleaned)
        sections = detect_sections(cleaned)
        _update(paper, 45, "Preprocessing sentences")
        sentences = preprocess_sections(sections, cleaned["pages"])
        if not sentences:
            raise ValueError("No reliable text sentences were found in the document.")
        _update(paper, 55, "Calculating TF-IDF")
        vectors, term_scores = build_sentence_vectors(sentences)
        _update(paper, 65, "Building TextRank graph")
        graph = build_similarity_graph(vectors)
        textrank = pagerank(graph)
        _update(paper, 75, "Scoring sentences")
        ranked = score_sentences(sentences, vectors, textrank,
                                 list(sorted(term_scores, key=term_scores.get, reverse=True))[:10],
                                 metadata["title"])
        _update(paper, 85, "Extracting keywords and removing redundancy")
        keywords = extract_keywords(cleaned["text"], term_scores)
        ranked = score_sentences(sentences, vectors, textrank, keywords, metadata["title"])
        _update(paper, 92, "Building structured summary")
        summary_data = build_structured_summary(ranked, vectors, keywords, length)
        _update(paper, 98, "Evaluating and saving")
        abstract = "\n".join(s["text"] for s in sections if s["canonical_name"] == "Abstract")
        if abstract:
            generated = "\n".join([
                summary_data["tldr"], summary_data["problem"], summary_data["method"],
                summary_data["dataset_setup"], summary_data["results"],
                summary_data["limitations"], summary_data["conclusion"],
            ])
            rouge = calculate_rouge(abstract, generated)
        else:
            empty = {"precision": 0.0, "recall": 0.0, "f1": 0.0}
            rouge = {"rouge_1": empty, "rouge_2": empty, "rouge_l": empty}
        elapsed = time.monotonic() - started
        with transaction.atomic():
            paper.title = metadata["title"] or Path(paper.original_filename).stem or paper.title
            paper.authors = metadata["authors"] or ""
            paper.publication_year = metadata["publication_year"]
            paper.raw_text = cleaned["text"]
            paper.page_count = extracted["page_count"]
            paper.word_count = extracted["word_count"]
            paper.status = "DONE"
            paper.progress_percent = 100
            paper.current_step = "Completed"
            paper.error_message = ""
            paper.save()
            paper.sections.all().delete()
            for section in sections:
                Section.objects.create(
                    paper=paper, name=section["canonical_name"],
                    order=section["order"], text=section["text"],
                    word_count=section["word_count"],
                    original_heading=section["original_heading"],
                    source_start=section["source_information"].get("char_start"),
                )
            Summary.objects.filter(paper=paper).delete()
            summary = Summary.objects.create(
                paper=paper,
                tldr=summary_data["tldr"],
                problem=summary_data["problem"],
                method=summary_data["method"],
                dataset_setup=summary_data["dataset_setup"],
                results=summary_data["results"],
                limitations=summary_data["limitations"],
                conclusion=summary_data["conclusion"],
                keywords=keywords,
                rouge_1=rouge["rouge_1"],
                rouge_2=rouge["rouge_2"],
                rouge_l=rouge["rouge_l"],
                processing_time=elapsed,
                summary_length_setting=length.upper(),
            )
            for rank, sentence in enumerate(summary_data["selected_sentences"], 1):
                SummarySentence.objects.create(
                    summary=summary,
                    section_name=sentence["section_name"],
                    sentence_text=sentence["sentence"],
                    score=sentence["score"],
                    rank=rank,
                    original_position=sentence["global_position"],
                    page_number=sentence["page_number"],
                    char_start=sentence["char_start"],
                    char_end=sentence["char_end"],
                )
        close_old_connections()
        return paper
    except Exception as exc:
        logger.exception("Paper processing failed")
        paper.status = "FAILED"
        paper.progress_percent = 0
        paper.error_message = str(exc)
        paper.save(update_fields=["status", "progress_percent", "error_message"])
        close_old_connections()
        return paper
