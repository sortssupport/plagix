from app.text.processing import (
    compute_stats,
    normalize,
    normalize_for_matching,
    split_paragraphs,
    split_sentences,
    tokenize,
)


def test_normalize_collapses_whitespace_and_newlines():
    raw = "Hello  world \r\n\r\n\r\n\r\nNext\tline​"
    assert normalize(raw) == "Hello world\n\nNext line"


def test_normalize_for_matching_casefolds_and_strips_accents():
    assert normalize_for_matching("Café “Quoted” It’s") == 'cafe "quoted" it\'s'


def test_tokenize_keeps_contractions_and_unicode_words():
    assert tokenize("It’s naïve, 2024 data_set!") == ["it's", "naive", "2024", "data", "set"]


def test_sentence_split_handles_abbreviations_and_initials():
    text = "Dr. Smith met J. Doe at 5 p.m. today. They argued! Did it end? Yes."
    sents = [s.text for s in split_sentences(text)]
    assert sents == ["Dr. Smith met J. Doe at 5 p.m. today.", "They argued!", "Did it end?", "Yes."]


def test_sentence_spans_point_into_source_text():
    text = "First one here.  Second one.\n\nThird paragraph sentence."
    for s in split_sentences(text):
        assert text[s.start : s.end] == s.text


def test_paragraphs():
    text = "Para one line one.\nline two.\n\nPara two."
    paras = split_paragraphs(text)
    assert [p.text for p in paras] == ["Para one line one.\nline two.", "Para two."]


def test_stats():
    stats = compute_stats("One two three. Four five!\n\nSix.")
    assert stats.words == 6
    assert stats.sentences == 3
    assert stats.paragraphs == 2


def test_empty_text_stats():
    stats = compute_stats("")
    assert (stats.words, stats.sentences, stats.paragraphs, stats.characters) == (0, 0, 0, 0)
