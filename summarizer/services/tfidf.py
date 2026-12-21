"""Manual sparse TF-IDF implementation."""
import math
from collections import Counter
from typing import Dict, Iterable, List, Tuple

def calculate_term_frequency(tokens: List[str]) -> Dict[str, float]:
    if not tokens:
        return {}
    counts = Counter(tokens)
    total = len(tokens)
    return {term: count / total for term, count in counts.items()}

def calculate_document_frequency(sentences: Iterable[List[str]]) -> Dict[str, int]:
    df = {}
    for tokens in sentences:
        for term in set(tokens):
            df[term] = df.get(term, 0) + 1
    return df

def calculate_idf(document_frequency: Dict[str, int], document_count: int) -> Dict[str, float]:
    return {term: math.log((document_count + 1) / (frequency + 1)) + 1
            for term, frequency in document_frequency.items()}

def calculate_tfidf(term_frequency: Dict[str, float], idf: Dict[str, float]) -> Dict[str, float]:
    return {term: frequency * idf.get(term, 0.0) for term, frequency in term_frequency.items()}

def cosine_similarity(vector_a: Dict[str, float], vector_b: Dict[str, float]) -> float:
    if not vector_a or not vector_b:
        return 0.0
    dot = sum(value * vector_b.get(term, 0.0) for term, value in vector_a.items())
    norm_a = math.sqrt(sum(value * value for value in vector_a.values()))
    norm_b = math.sqrt(sum(value * value for value in vector_b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return max(0.0, dot / (norm_a * norm_b))

def build_sentence_vectors(sentences: List[Dict]) -> Tuple[Dict[int, Dict[str, float]], Dict[str, float]]:
    token_lists = [sentence["tokens"] for sentence in sentences]
    df = calculate_document_frequency(token_lists)
    idf = calculate_idf(df, len(token_lists))
    vectors = {}
    for position, sentence in enumerate(sentences):
        vectors[position] = calculate_tfidf(calculate_term_frequency(sentence["tokens"]), idf)
    term_scores = calculate_document_term_scores(vectors)
    return vectors, term_scores

def calculate_document_term_scores(vectors: Dict[int, Dict[str, float]]) -> Dict[str, float]:
    scores = {}
    for vector in vectors.values():
        for term, value in vector.items():
            scores[term] = scores.get(term, 0.0) + value
    return scores
