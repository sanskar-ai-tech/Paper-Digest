from summarizer.services.preprocessor import preprocess_sections, split_sentences


def test_initialisms_are_not_split_by_period_spacing():
    assert split_sentences(
        "The U.S. system ranks scientific papers with local features accurately."
    ) == [
        "The U.S. system ranks scientific papers with local features accurately."
    ]


def test_offsets_and_page_numbers_follow_each_repeated_sentence():
    sentence = "The U.S. system ranks scientific papers with local features accurately."
    text = f"{sentence}\n\n{sentence}"
    second_page_start = len(sentence) + 2
    sections = [{
        "canonical_name": "Introduction",
        "text": text,
        "source_information": {"char_start": 0},
    }]
    pages = [
        {"page_number": 1, "text": sentence, "char_start": 0, "char_end": len(sentence)},
        {
            "page_number": 2,
            "text": sentence,
            "char_start": second_page_start,
            "char_end": second_page_start + len(sentence),
        },
    ]

    records = preprocess_sections(sections, pages)

    assert [record["char_start"] for record in records] == [0, second_page_start]
    assert [record["char_end"] for record in records] == [
        len(sentence), second_page_start + len(sentence)
    ]
    assert [record["page_number"] for record in records] == [1, 2]
