"""Manual TextRank graph construction and PageRank power iteration."""
from typing import Dict, Iterable
from .tfidf import cosine_similarity

def build_similarity_graph(vectors: Dict[int, Dict[str, float]], threshold: float = 0.10) -> Dict[int, Dict[int, float]]:
    ids = list(vectors)
    graph = {sentence_id: {} for sentence_id in ids}
    for i in ids:
        for j in ids:
            if i == j:
                continue
            similarity = cosine_similarity(vectors[i], vectors[j])
            if similarity >= threshold:
                graph[i][j] = similarity
    return graph

def pagerank(graph: Dict[int, Dict[int, float]], damping: float = 0.85,
             max_iterations: int = 100, tolerance: float = 1e-4) -> Dict[int, float]:
    if not graph:
        return {}
    nodes = list(graph)
    ranks = {node: 1.0 / len(nodes) for node in nodes}
    for _ in range(max_iterations):
        new_ranks = {}
        dangling = sum(ranks[node] for node in nodes if not graph[node])
        for node in nodes:
            inbound = sum(
                ranks[source] * weight / sum(graph[source].values())
                for source, outgoing in graph.items()
                if source != node
                for target, weight in outgoing.items()
                if target == node
            ) if graph else 0.0
            dangling_share = dangling / len(nodes)
            new_ranks[node] = (1 - damping) / len(nodes) + damping * (inbound + dangling_share)
        total = sum(new_ranks.values()) or 1.0
        new_ranks = {node: value / total for node, value in new_ranks.items()}
        if max(abs(new_ranks[node] - ranks[node]) for node in nodes) < tolerance:
            ranks = new_ranks
            break
        ranks = new_ranks
    maximum = max(ranks.values()) or 1.0
    minimum = min(ranks.values())
    span = maximum - minimum
    return {node: (value - minimum) / span if span else 1.0 for node, value in ranks.items()}
