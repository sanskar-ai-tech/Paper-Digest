"""Sentence splitting, filtering and manual tokenization."""
import re
import nltk
from typing import Dict, List
from django.conf import settings

ACADEMIC_STOPWORDS = {"paper", "propose", "figure", "table", "section"}

def configure_nltk() -> None:
    nltk.data.path.insert(0, str(settings.NLTK_DATA_PATH))

def split_sentences(text: str) -> List[str]:
    configure_nltk()
    abbreviations = ["et al.", "Fig.", "Eq.", "e.g.", "i.e.", "Dr.", "Prof.", "vs."]
    protected = text
    for i, abbreviation in enumerate(abbreviations):
        protected = protected.replace(abbreviation, f"__ABBR{i}__")
    protected = re.sub(r"\.(?=\s*[A-Z])", ". ", protected)
    for i, abbreviation in enumerate(abbreviations):
        protected = protected.replace(f"__ABBR{i}__", abbreviation)
    try:
        return nltk.sent_tokenize(protected)
    except LookupError as exc:
        raise RuntimeError("NLTK Punkt data is missing. Run python setup_nltk.py.") from exc

def tokenize(sentence: str) -> List[str]:
    configure_nltk()
    try:
        from nltk.corpus import stopwords
        stopword_set = set(stopwords.words("english")) | ACADEMIC_STOPWORDS
        from nltk.stem import WordNetLemmatizer
        lemmatizer = WordNetLemmatizer()
    except LookupError as exc:
        raise RuntimeError("NLTK stopwords or WordNet data is missing. Run python setup_nltk.py.") from exc
    tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", sentence.lower())
    result = []
    for token in tokens:
        token = token.replace("'", "")
        if token and token not in stopword_set and len(token) > 1:
            result.append(lemmatizer.lemmatize(token))
    return result

def preprocess_sections(sections: List[Dict], cleaned_pages: List[Dict]) -> List[Dict]:
    """Return filtered sentence records with source positions."""
    sentences = []
    global_position = 0
    for section in sections:
        section_text = section["text"]
        section_position = 0
        for sentence in split_sentences(section_text):
            sentence = re.sub(r"\s+", " ", sentence).strip()
            words = sentence.split()
            digits = sum(c.isdigit() for c in sentence)
            digit_ratio = digits / max(1, len(sentence))
            symbol_ratio = sum(not c.isalnum() and not c.isspace() for c in sentence) / max(1, len(sentence))
            if len(words) < 6 or len(words) > 80:
                continue
            if digit_ratio > 0.35 and len(re.findall(r"\b\d+(?:\.\d+)?%?\b", sentence)) > 8:
                continue
            if symbol_ratio > 0.35:
                continue
            char_start = section_text.find(sentence)
            page_number = _find_page(sentence, cleaned_pages)
            sentences.append({
                "sentence": sentence,
                "tokens": tokenize(sentence),
                "section_name": section["canonical_name"],
                "global_position": global_position,
                "section_position": section_position,
                "page_number": page_number,
                "char_start": char_start if char_start >= 0 else None,
                "char_end": char_start + len(sentence) if char_start >= 0 else None,
            })
            global_position += 1
            section_position += 1
    return sentences

def _find_page(sentence: str, pages: List[Dict]) -> int:
    for page in pages:
        if sentence[:40] and sentence[:40] in page["text"]:
            return page["page_number"]
    return None
