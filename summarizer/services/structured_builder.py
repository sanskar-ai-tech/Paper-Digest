"""Construct the required extractive structured summary."""
from typing import Dict, List
from .mmr import select_mmr
from ..constants import NOT_SPECIFIED

TARGETS = {
    "SHORT": {"tldr": 1, "problem": 1, "method": 2, "dataset": 1, "results": 2, "limitations": 1, "conclusion": 1},
    "MEDIUM": {"tldr": 2, "problem": 3, "method": 3, "dataset": 2, "results": 3, "limitations": 2, "conclusion": 2},
    "DETAILED": {"tldr": 2, "problem": 4, "method": 5, "dataset": 3, "results": 5, "limitations": 3, "conclusion": 3},
}

def _section_sentences(ranked: List[Dict], names: List[str]) -> List[Dict]:
    return [s for s in ranked if s["section_name"] in names]

def _select(ranked: List[Dict], names: List[str], limit: int,
            vectors: Dict[int, Dict[str, float]]) -> List[Dict]:
    candidates = _section_sentences(ranked, names)
    if not candidates:
        return []
    scores = {i: candidates[i]["score"] for i in range(len(candidates))}
    vectors_subset = {i: vectors.get(candidates[i]["global_position"], {}) for i in range(len(candidates))}
    selected = select_mmr(candidates, vectors_subset, scores, min(limit, len(candidates)))
    return selected

def _join(items: List[Dict]) -> str:
    text = " ".join(item["sentence"].strip() for item in items)
    return text if text else NOT_SPECIFIED

def build_structured_summary(ranked: List[Dict], vectors: Dict[int, Dict[str, float]],
                             keywords: List[str], length: str) -> Dict:
    """Build all required summary fields using extractive sentence selection."""
    length = length.upper()
    targets = TARGETS.get(length, TARGETS["MEDIUM"])
    abstract = _section_sentences(ranked, ["Abstract"])
    conclusion = _section_sentences(ranked, ["Conclusion"])
    tldr_candidates = sorted(
        abstract + conclusion + [s for s in ranked if s["section_name"] not in ("Abstract", "Conclusion")],
        key=lambda s: (-s["score"], s["global_position"]),
    )
    tldr_ids = set()
    tldr = []
    for sentence in tldr_candidates:
        if sentence["global_position"] not in tldr_ids:
            tldr.append(sentence)
            tldr_ids.add(sentence["global_position"])
        if len(tldr) >= targets["tldr"]:
            break
    problem = _select(ranked, ["Abstract", "Introduction"], targets["problem"], vectors)
    method = _select(ranked, ["Methodology"], targets["method"], vectors)
    dataset = _select(ranked, ["Experiments"], targets["dataset"], vectors)
    if not dataset:
        dataset = _select(ranked, ["Methodology"], targets["dataset"], vectors)
    results = _select(ranked, ["Results", "Experiments"], targets["results"], vectors)
    limitations = _select(ranked, ["Limitations"], targets["limitations"], vectors)
    conclusion_sentences = _select(ranked, ["Conclusion"], targets["conclusion"], vectors)
    if not conclusion_sentences:
        conclusion_sentences = _select(ranked, ["Results"], targets["conclusion"], vectors)
    selected_sentences = []
    selected_positions = set()
    for group in (tldr, problem, method, dataset, results, limitations, conclusion_sentences):
        for sentence in group:
            position = sentence["global_position"]
            if position not in selected_positions:
                selected_sentences.append(sentence)
                selected_positions.add(position)
    return {
        "tldr": _join(tldr),
        "problem": _join(problem),
        "method": _join(method),
        "dataset_setup": _join(dataset),
        "results": _join(results),
        "limitations": _join(limitations),
        "conclusion": _join(conclusion_sentences),
        "keywords": keywords,
        "selected_sentences": selected_sentences,
    }
