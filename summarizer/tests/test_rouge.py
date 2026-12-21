from summarizer.services.evaluation import calculate_rouge

def test_identical_and_different():
    identical = calculate_rouge("model paper results", "model paper results")
    assert identical["rouge_1"]["f1"] == 1.0
    different = calculate_rouge("apple orange", "database kernel")
    assert different["rouge_1"]["f1"] == 0.0

def test_empty():
    result = calculate_rouge("", "")
    assert result["rouge_l"] == {"precision": 0.0, "recall": 0.0, "f1": 0.0}
