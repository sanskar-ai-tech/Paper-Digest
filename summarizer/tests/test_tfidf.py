from summarizer.services.tfidf import calculate_term_frequency, calculate_document_frequency, calculate_idf, calculate_tfidf, cosine_similarity

def test_manual_tfidf():
    tf = calculate_term_frequency(["model", "model", "paper"])
    assert tf["model"] == 2 / 3
    df = calculate_document_frequency([["model"], ["paper"]])
    idf = calculate_idf(df, 2)
    vector = calculate_tfidf(tf, idf)
    assert vector

def test_cosine_empty_identical_and_zero():
    assert cosine_similarity({}, {}) == 0
    assert cosine_similarity({"a": 1.0}, {"a": 1.0}) == 1
    assert cosine_similarity({"a": 0.0}, {"b": 0.0}) == 0
