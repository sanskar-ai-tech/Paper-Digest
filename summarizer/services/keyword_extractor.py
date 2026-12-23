"""Manual RAKE-inspired keyword extraction."""
import re
from typing import Dict, List

import nltk
from django.conf import settings

GENERIC = {"study", "paper", "method", "approach", "result", "results", "analysis"}
WORD_RE = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")


def _candidate_phrases(text: str, stopwords_set: set) -> List[str]:
    candidates = []
    phrase_words = []
    previous_end = 0

    def flush():
        if phrase_words and len(phrase_words) <= 5:
            candidates.append(" ".join(phrase_words))
        phrase_words.clear()

    for match in WORD_RE.finditer(text.lower()):
        if re.search(r"[^a-z\s'-]", text[previous_end:match.start()], re.IGNORECASE):
            flush()
        word = match.group(0).replace("'", "").replace("-", "")
        if word in stopwords_set:
            flush()
        else:
            phrase_words.append(word)
        previous_end = match.end()
    flush()
    return candidates


def extract_keywords(text: str, tfidf_scores: Dict[str, float], top_n: int = 10) -> List[str]:
    """Extract and rank candidate keyphrases without a pretrained model."""
    nltk.data.path.insert(0, str(settings.NLTK_DATA_PATH))
    from nltk.corpus import stopwords

    stopwords_set = set(stopwords.words("english"))
    candidates = [
        phrase for phrase in _candidate_phrases(text, stopwords_set)
        if not any(token in GENERIC for token in phrase.split())
    ]
    frequency = {}
    degree = {}
    for phrase in candidates:
        tokens = phrase.split()
        for token in tokens:
            frequency[token] = frequency.get(token, 0) + 1
            degree[token] = degree.get(token, 0) + len(tokens)
    word_scores = {
        word: degree[word] / frequency[word]
        for word in frequency
    }
    unique_candidates = sorted(set(candidates), key=lambda phrase: (
        -sum(word_scores.get(token, 0) for token in phrase.split()), phrase
    ))
    ranked = []
    for phrase in unique_candidates:
        tokens = phrase.split()
        rake = sum(word_scores.get(token, 0) for token in tokens) / len(tokens)
        tfidf = sum(tfidf_scores.get(token, 0) for token in tokens) / len(tokens)
        ranked.append((0.6 * rake + 0.4 * tfidf, phrase))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return [phrase for _, phrase in ranked[:top_n]]
