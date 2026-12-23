"""Sentence splitting, filtering and manual tokenization."""
import re
import nltk
from typing import Dict, List, Optional, Tuple
from django.conf import settings

ACADEMIC_STOPWORDS = {"paper", "propose", "figure", "table", "section"}

def configure_nltk() -> None:
    nltk.data.path.insert(0, str(settings.NLTK_DATA_PATH))


def _sentence_spans(text: str) -> List[Tuple[int, int]]:
    configure_nltk()
    try:
        tokenizer = nltk.tokenize.PunktTokenizer("english")
        return list(tokenizer.span_tokenize(text))
    except LookupError as exc:
        raise RuntimeError("NLTK Punkt data is missing. Run python setup_nltk.py.") from exc


def split_sentences(text: str) -> List[str]:
    return [text[start:end] for start, end in _sentence_spans(text)]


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
        source_information = section.get("source_information", {})
        source_start = (
            source_information.get("char_start")
            if isinstance(source_information, dict)
            else None
        )
        if not isinstance(source_start, int):
            source_start = None
        section_position = 0
        for local_start, local_end in _sentence_spans(section_text):
            while local_start < local_end and section_text[local_start].isspace():
                local_start += 1
            while local_end > local_start and section_text[local_end - 1].isspace():
                local_end -= 1
            if local_start == local_end:
                continue
            sentence = section_text[local_start:local_end]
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
            char_start = source_start + local_start if source_start is not None else None
            char_end = source_start + local_end if source_start is not None else None
            page_number = _find_page(char_start, char_end, cleaned_pages)
            sentences.append({
                "sentence": sentence,
                "tokens": tokenize(sentence),
                "section_name": section["canonical_name"],
                "global_position": global_position,
                "section_position": section_position,
                "page_number": page_number,
                "char_start": char_start,
                "char_end": char_end,
            })
            global_position += 1
            section_position += 1
    return sentences

def _find_page(
    char_start: Optional[int], char_end: Optional[int], pages: List[Dict]
) -> Optional[int]:
    if char_start is None or char_end is None:
        return None
    for page in pages:
        page_start = page.get("char_start")
        page_end = page.get("char_end")
        if (isinstance(page_start, int) and isinstance(page_end, int)
                and page_start <= char_start < page_end):
            return page["page_number"]
    return None
