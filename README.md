# ResearchIQ

ResearchIQ is a Django web application that lets you upload academic PDF research papers and generate structured summaries with keyword extraction, source tracing, collections, and paper comparison.

## Features

- PDF upload with drag-and-drop and summary depth selection (`Short`, `Medium`, `Detailed`)
- Dashboard with paper stats, charts, recent papers, and activity feed
- Live background processing with step-by-step progress tracking
- Structured summary view with section outline, source highlighting, and keyword tags
- Paper library with list/grid views, search, filters, sorting, and pagination
- Research collections to organize papers by topic
- Side-by-side comparison of 2–4 papers with keyword overlap
- Global search (`Ctrl` / `Cmd + K`)
- Export summaries as PDF, Markdown, or TXT
- Dark and light themes

## Tech Stack

- **Backend:** Django 5, SQLite
- **Frontend:** Django Templates, Bootstrap 5, CSS, JavaScript
- **NLP:** `pdfplumber`, NLTK, NumPy, TF-IDF, TextRank, MMR, RAKE, ROUGE
- **Exports:** ReportLab

## Setup & Run

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python setup_nltk.py
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

## CLI

```powershell
python manage.py summarize_pdf sample.pdf --length medium
```

Options: `short`, `medium`, `detailed`.

## Tests

```powershell
pytest -v
python manage.py check
```
