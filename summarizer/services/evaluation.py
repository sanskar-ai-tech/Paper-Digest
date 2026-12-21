"""Manual ROUGE-1, ROUGE-2 and ROUGE-L evaluation."""
import re
from typing import Dict, Iterable

def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())

def _ngrams(tokens: list[str], size: int) -> list[str]:
    return [" ".join(tokens[i:i + size]) for i in range(len(tokens) - size + 1)]

def _overlap(reference: list[str], generated: list[str]) -> int:
    remaining = list(reference)
    overlap = 0
    for item in generated:
        if item in remaining:
            overlap += 1
            remaining.remove(item)
    return overlap

def _lcs_length(reference: list[str], generated: list[str]) -> int:
    if not reference or not generated:
        return 0
    previous = [0] * (len(generated) + 1)
    for ref_item in reference:
        current = [0]
        for j, gen_item in enumerate(generated, 1):
            current.append(previous[j - 1] + 1 if ref_item == gen_item else max(previous[j], current[-1]))
        previous = current
    return previous[-1]

def score_ngrams(reference_text: str, generated_text: str, size: int) -> Dict[str, float]:
    reference = _ngrams(tokenize(reference_text), size)
    generated = _ngrams(tokenize(generated_text), size)
    overlap = _overlap(reference, generated)
    precision = overlap / len(generated) if generated else 0.0
    recall = overlap / len(reference) if reference else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}

def score_rouge_l(reference_text: str, generated_text: str) -> Dict[str, float]:
    reference = tokenize(reference_text)
    generated = tokenize(generated_text)
    overlap = _lcs_length(reference, generated)
    precision = overlap / len(generated) if generated else 0.0
    recall = overlap / len(reference) if reference else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}

def calculate_rouge(reference_text: str, generated_text: str) -> Dict[str, Dict[str, float]]:
    """Calculate all ROUGE variants manually."""
    if not reference_text.strip() or not generated_text.strip():
        empty = {"precision": 0.0, "recall": 0.0, "f1": 0.0}
        return {"rouge_1": empty, "rouge_2": empty, "rouge_l": empty}
    return {
        "rouge_1": score_ngrams(reference_text, generated_text, 1),
        "rouge_2": score_ngrams(reference_text, generated_text, 2),
        "rouge_l": score_rouge_l(reference_text, generated_text),
    }
