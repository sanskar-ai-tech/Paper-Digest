from summarizer.services.textrank import build_similarity_graph, pagerank

def test_pagerank_dangling_and_normalized():
    graph = {0: {}, 1: {}}
    result = pagerank(graph)
    assert set(result) == {0, 1}
    assert abs(sum(result.values()) - 2) < 1e-9

def test_similarity_threshold():
    graph = build_similarity_graph({0: {"a": 1.0}, 1: {"b": 1.0}}, threshold=0.5)
    assert graph == {0: {}, 1: {}}
