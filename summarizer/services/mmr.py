"""Manual Maximal Marginal Relevance redundancy reduction."""
from typing import Dict, List
from .tfidf import cosine_similarity

def select_mmr(sentences: List[Dict], vectors: Dict[int, Dict[str, float]],
               scores: Dict[int, float], limit: int, lambda_value: float = 0.7) -> List[Dict]:
    """Select relevant, diverse sentences and return original-position ordering."""
    if not sentences or limit <= 0:
        return []
    ids = list(range(len(sentences)))
    if limit >= len(ids):
        selected_ids = ids[:]
    else:
        selected_ids = []
        remaining = set(ids)
        first = max(remaining, key=lambda i: (scores.get(i, 0.0), -i))
        selected_ids.append(first)
        remaining.remove(first)
        while remaining and len(selected_ids) < limit:
            def mmr_score(i):
                relevance = scores.get(i, 0.0)
                redundancy = max(
                    (cosine_similarity(vectors.get(i, {}), vectors.get(j, {}))
                     for j in selected_ids),
                    default=0.0,
                )
                return lambda_value * relevance - (1 - lambda_value) * redundancy
            chosen = max(remaining, key=lambda i: (mmr_score(i), -i))
            selected_ids.append(chosen)
            remaining.remove(chosen)
    selected = []
    for position, sentence_id in enumerate(sorted(selected_ids, key=lambda i: sentences[i]["global_position"])):
        item = dict(sentences[sentence_id])
        item["mmr_score"] = scores.get(sentence_id, 0.0)
        selected.append(item)
    return selected
