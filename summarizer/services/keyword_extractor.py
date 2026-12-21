"""Manual RAKE-inspired keyword extraction."""
import re
from typing import Dict, List

GENERIC = {"study", "paper", "method", "approach", "result", "results", "analysis"}

def extract_keywords(text: str, tfidf_scores: Dict[str, float], top_n: int = 10) -> List[str]:
    """Extract and rank candidate keyphrases without a pretrained model."""
    from nltk.corpus import stopwords
    stopwords_set = set(stopwords.words("english"))
    words = re.findall(r"[A-Za-z][A-Za-z-]+", text.lower())
    candidates = []
    for match in re.finditer(r"[A-Za-z][A-Za-z0-9 -]{2,80}", text):
        phrase = re.sub(r"\s+", " ", match.group(0)).strip().lower()
        tokens = re.findall(r"[a-z]+", phrase)
        if not tokens or len(tokens) > 5:
            continue
        if all(token in stopwords_set for token in tokens):
            continue
        if phrase in GENERIC or any(token in GENERIC for token in tokens):
            continue
        candidates.append(phrase)
    frequency = {}
    degree = {}
    for phrase in candidates:
        tokens = re.findall(r"[a-z]+", phrase)
        for token in set(tokens):
            frequency[token] = frequency.get(token, 0) + 1
            degree[token] = degree.get(token, 0) + len(tokens)
    word_scores = {word: degree.get(word, 0) / max(1, frequency.get(word, 1))
                   for word in frequency}
    unique_candidates = sorted(set(candidates), key=lambda p: (-sum(word_scores.get(t, 0) for t in re.findall(r"[a-z]+", p)), p))
    ranked = []
    seen = set()
    for phrase in unique_candidates:
        if phrase in seen:
            continue
        tokens = re.findall(r"[a-z]+", phrase)
        rake = sum(word_scores.get(token, 0) for token in tokens) / max(1, len(tokens))
        tfidf = sum(tfidf_scores.get(token, 0) for token in tokens) / max(1, len(tokens))
        score = 0.6 * rake + 0.4 * tfidf
        ranked.append((score, phrase))
        seen.add(phrase)
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return [phrase for _, phrase in ranked[:top_n]]
