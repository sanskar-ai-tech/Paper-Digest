# PaperDigest

PaperDigest is an Django application that uploads academic PDF papers and produces an extractive structured summary using NLP algorithms. It uses no external LLM or pretrained summarization model.

## Features

- PDF upload with drag-and-drop and validation
- Local PDF extraction, including gutter-based two-column detection
- First-page title and author extraction using PDF font and position metadata
- Section detection and traceable source sentences
- Manual TF-IDF, cosine similarity, TextRank, PageRank, feature scoring, MMR, RAKE and ROUGE
- Structured TL;DR, methods, results, limitations and conclusion summaries
- Thread-based background processing and status polling
- History search, filtering, sorting, pagination and deletion
- PDF, TXT and Markdown exports
- Reprocessing of previously uploaded PDFs
- Local-light and dark themes

## Architecture

```text
PDF Upload
    |
    v
Django Web Application
    |
    v
Background Processing Thread
    |
    v
PDF Text Extraction
    |
    v
Text Cleaning and Metadata Extraction
    |
    v
Section Detection
    |
    v
Sentence Preprocessing
    |
    v
TF-IDF
    |
    v
TextRank
    |
    v
Feature-Based Sentence Scoring
    |
    v
RAKE Keyword Extraction
    |
    v
MMR Redundancy Removal
    |
    v
Structured Summary Builder
    |
    v
ROUGE Evaluation
    |
    v
SQLite Database
    |
    v
Result Dashboard / Export
```

## Algorithms

- **TF-IDF:** Every sentence is a document. Term frequency is normalized by sentence length, while IDF uses `log((N+1)/(df+1))+1`.
- **Cosine similarity:** Sparse vectors are compared with `dot(a,b)/(||a|| ||b||)`.
- **TextRank:** Sentences form a weighted graph above a configurable 0.10 cosine threshold. PageRank uses damping 0.85 and distributes dangling-rank mass uniformly.
- **Feature scoring:** TextRank, mean top-term TF-IDF, position, cue phrases, keyword/title overlap and numeric evidence are normalized and weighted.
- **MMR:** `lambda * relevance - (1-lambda) * max_similarity` reduces redundant selections. Lambda defaults to 0.7.
- **RAKE:** Candidate phrases are split around stopwords; word degree and frequency produce word scores, candidate scores and final keyword rankings.
- **ROUGE-1/2:** Precision, recall and F1 are calculated from overlapping unigrams/bigrams.
- **ROUGE-L:** F1 is calculated from longest common subsequence overlap.

## Installation

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python setup_nltk.py
python manage.py makemigrations summarizer
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

When upgrading an existing local database, run `python manage.py migrate`. Existing generic "Untitled research paper" records receive their uploaded filename as a visible fallback title; open the record and choose **Reprocess PDF** to extract its actual paper title and authors.

Copy `.env.example` to `.env` when deploying environment-specific settings. No environment loader is bundled; set variables in the shell or add a loader if desired.

## CLI

```powershell
python manage.py summarize_pdf sample.pdf --length medium
```

Allowed lengths are `short`, `medium` and `detailed`.

## Testing

```powershell
pytest -v
python manage.py check
python manage.py makemigrations --check
```

## Local Runtime

The application makes no runtime API calls and does not download NLP models. NLTK resources must be prepared locally through `setup_nltk.py`. Bootstrap is vendored into Django static files.

## Limitations

- Summaries are extractive and may not capture semantic paraphrases.
- PDF extraction may fail for poorly formatted or scanned documents.
- Two-column extraction is heuristic.
- OCR is disabled by default.
- Thread processing is lost after a process restart; restarted jobs are marked failed.
- ROUGE indicates lexical overlap with the abstract and is not factual accuracy.

## Screenshots

Screenshots can be captured after running the application:

- Home and upload interface

![PaperDigest home page with a PDF upload drop zone, upload controls, and academic paper summarization interface][defhttps://github.com/sanskar-ai-tech/Paper-Digest/blob/main/3380f3d5-b566-4f8e-afd8-96c09ddd9f30.png]


- Processing page

![PaperDigest processing page][defhttps://github.com/sanskar-ai-tech/Paper-Digest/blob/main/80118875-6b30-432d-9538-bec5406f1240.png]


- Result dashboard

![Result Page][defhttps://github.com/sanskar-ai-tech/Paper-Digest/blob/main/52f4f761-bf17-46c0-9dd8-e997a9c57402.png]


- History page

![History Page][defhttps://github.com/sanskar-ai-tech/Paper-Digest/blob/main/affe0724-5ab7-4099-8382-795b253d6dfc.png]




[defhttps://github.com/sanskar-ai-tech/Paper-Digest/blob/main/3380f3d5-b566-4f8e-afd8-96c09ddd9f30.png]: image.png
[defhttps://github.com/sanskar-ai-tech/Paper-Digest/blob/main/80118875-6b30-432d-9538-bec5406f1240.png]: image-1.png
[defhttps://github.com/sanskar-ai-tech/Paper-Digest/blob/main/52f4f761-bf17-46c0-9dd8-e997a9c57402.png]: image-2.png
[def]: image-3.png