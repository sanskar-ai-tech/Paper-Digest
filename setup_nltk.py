from pathlib import Path
import nltk

DATA_DIR = Path(__file__).resolve().parent / "nltk_data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

resources = ["punkt", "punkt_tab", "stopwords", "wordnet", "omw-1.4"]
for resource in resources:
    nltk.download(resource, download_dir=str(DATA_DIR), quiet=False)
