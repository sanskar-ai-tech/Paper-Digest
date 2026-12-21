from summarizer.services.mmr import select_mmr

def test_mmr_empty_and_position_order():
    assert select_mmr([], {}, {}, 3) == []
    sentences = [
        {"sentence": "A", "global_position": 2},
        {"sentence": "B", "global_position": 1},
    ]
    vectors = {0: {"a": 1.0}, 1: {"b": 1.0}}
    selected = select_mmr(sentences, vectors, {0: 0.9, 1: 0.8}, 2)
    assert [item["global_position"] for item in selected] == [1, 2]
