"""Combine TextRank and hand-crafted sentence features."""
import re
from typing import Dict, List

WEIGHTS = {
    "textrank": 0.35,
    "tfidf": 0.20,
    "position": 0.10,
    "cues": 0.15,
    "overlap": 0.15,
    "numeric": 0.05,
}

POSITIVE_CUES = (
    "we propose", "we present", "this paper", "our approach", "results show",
    "outperforms", "achieves", "in conclusion", "limitation", "future work",
    "dataset", "we evaluate",
)
NEGATIVE_CUES = ("for example", "however")

def _normalise(values: Dict[int, float]) -> Dict[int, float]:
    if not values:
        return {}
    minimum = min(values.values())
    maximum = max(values.values())
    span = maximum - minimum
    return {key: (value - minimum) / span if span else 1.0 for key, value in values.items()}

def score_sentences(sentences: List[Dict], vectors: Dict[int, Dict[str, float]],
                   textrank: Dict[int, float], keywords: List[str], title: str,
                   weights: Dict[str, float] = None) -> List[Dict]:
    """Score sentences and return a ranked copy with feature details."""
    weights = weights or WEIGHTS
    tfidf_scores = {}
    for i, vector in vectors.items():
        top = sorted(vector.values(), reverse=True)[:5]
        tfidf_scores[i] = sum(top) / len(top) if top else 0.0
    tfidf_scores = _normalise(tfidf_scores)
    keyword_terms = set()
    for phrase in keywords:
        keyword_terms.update(re.findall(r"[a-z]+", phrase.lower()))
    title_terms = set(re.findall(r"[a-z]+", title.lower()))
    ranked = []
    section_positions = {}
    for i, sentence in enumerate(sentences):
        section = sentence["section_name"]
        section_positions.setdefault(section, [])
        section_positions[section].append(i)
    for i, sentence in enumerate(sentences):
        section_indices = section_positions[sentence["section_name"]]
        position_ratio = section_indices.index(i) / max(1, len(section_indices) - 1)
        position_score = 1.0 if position_ratio == 0 or position_ratio == 1 else 0.35
        text = sentence["sentence"].lower()
        cue_score = sum(1 for cue in POSITIVE_CUES if cue in text)
        cue_score -= sum(1 for cue in NEGATIVE_CUES if text.startswith(cue))
        cue_score = max(0.0, min(1.0, (cue_score + 1) / 5))
        terms = set(sentence["tokens"])
        overlap = len((terms & keyword_terms) | (terms & title_terms)) / max(1, len(terms))
        numeric = 0.0
        if sentence["section_name"] in ("Results", "Experiments"):
            metrics = ("accuracy", "precision", "recall", "f1", "percent", "p-value",
                       "bleu", "rouge", "auc")
            if any(metric in text for metric in metrics) and re.search(r"\d", text):
                numeric = 1.0
        features = {
            "textrank": textrank.get(i, 0.0),
            "tfidf": tfidf_scores.get(i, 0.0),
            "position": position_score,
            "cues": cue_score,
            "overlap": min(1.0, overlap),
            "numeric": numeric,
        }
        final_score = sum(features[name] * weights[name] for name in WEIGHTS)
        item = dict(sentence)
        item["score"] = final_score
        item["features"] = features
        ranked.append(item)
    return sorted(ranked, key=lambda x: (-x["score"], x["global_position"]))
