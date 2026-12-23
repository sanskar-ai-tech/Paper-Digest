from summarizer.services.keyword_extractor import extract_keywords


def test_rake_splits_phrases_at_stopwords_and_keeps_word_boundaries():
    keywords = extract_keywords(
        "Neural networks are effective and graph models are robust.",
        {},
        top_n=10,
    )

    assert "neural networks" in keywords
    assert "graph models" in keywords
    assert "neural networks and graph models" not in keywords
    assert all(keyword != "nts" for keyword in keywords)
