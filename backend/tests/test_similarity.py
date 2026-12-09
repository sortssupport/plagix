from app.engines.similarity import (
    TfIdf,
    compare_with_references,
    cosine,
    exact_passages,
    fingerprints,
    internal_duplication,
    jaccard,
    merge_spans,
)
from app.text.processing import tokenize, tokenize_with_offsets

SHARED = (
    "The mitochondrion is the powerhouse of the cell and produces most of the chemical "
    "energy needed to power biochemical reactions"
)
REF = f"Background material. {SHARED}. Unrelated closing remarks about the weather today."
DOC = f"My essay begins with an original thought about biology. {SHARED}. Then I conclude in my own words."


def test_fingerprints_identical_texts_match_fully():
    toks = tokenize(SHARED)
    assert jaccard(fingerprints(toks), fingerprints(toks)) == 1.0


def test_fingerprints_unrelated_texts_do_not_match():
    a = tokenize("Quantum chromodynamics describes strong interactions between quarks and gluons")
    b = tokenize("The recipe calls for flour sugar butter eggs and a pinch of salt today")
    assert jaccard(fingerprints(a), fingerprints(b)) == 0.0


def test_cosine_bounds():
    tf = TfIdf([["a", "b"], ["c", "d"]])
    assert abs(cosine(tf.vector(["a", "b"]), tf.vector(["a", "b"])) - 1.0) < 1e-9
    assert cosine(tf.vector(["a", "b"]), tf.vector(["c", "d"])) == 0.0


def test_exact_passage_offsets_cover_shared_text():
    passages = exact_passages(tokenize_with_offsets(DOC), tokenize_with_offsets(REF))
    assert len(passages) == 1
    p = passages[0]
    assert DOC[p.doc_start : p.doc_end] == SHARED
    assert REF[p.ref_start : p.ref_end] == SHARED
    assert p.words == len(tokenize(SHARED))


def test_exact_matching_is_case_and_quote_insensitive():
    passages = exact_passages(tokenize_with_offsets(DOC.upper()), tokenize_with_offsets(REF))
    assert passages and passages[0].words == len(tokenize(SHARED))


def test_no_match_below_ngram_threshold():
    doc = "the cell and produces most of"  # 6 words < n=8
    assert exact_passages(tokenize_with_offsets(doc), tokenize_with_offsets(REF)) == []


def test_compare_percentage_and_no_double_counting():
    # Same reference supplied twice must not double the matched words.
    res = compare_with_references(DOC, [("r1", "Ref 1", REF), ("r2", "Ref 2", REF)])
    shared_words = len(tokenize(SHARED))
    assert res.matched_words == shared_words
    assert res.total_words == len(tokenize(DOC))
    assert res.similarity_percent == round(100 * shared_words / res.total_words, 2)
    assert all(r.matched_words == shared_words for r in res.references)


def test_near_duplicate_sentence_detected():
    ref = "Climate change significantly increases the frequency of extreme weather events across the globe."
    doc = "Climate change significantly increases the frequency of extreme weather events around the globe."
    res = compare_with_references(doc, [("r", "R", ref)])
    kinds = {p.kind for r in res.references for p in r.passages}
    assert "exact" in kinds or "near_duplicate" in kinds
    assert res.similarity_percent > 70


def test_unrelated_reference_scores_zero():
    res = compare_with_references(DOC, [("r", "R", "Totally different content about cooking pasta al dente.")])
    assert res.matched_words == 0
    assert res.similarity_percent == 0.0


def test_internal_duplication_finds_repeated_sentence():
    text = (
        "Renewable energy adoption has grown rapidly in the last decade. "
        "Solar panels became much cheaper. "
        "Renewable energy adoption has grown rapidly in the last decade."
    )
    res = internal_duplication(text)
    assert len(res.pairs) == 1
    assert res.pairs[0].cosine >= 0.99
    assert res.duplicated_words == len(tokenize("Renewable energy adoption has grown rapidly in the last decade"))


def test_internal_duplication_none():
    res = internal_duplication("Each sentence here is unique in content. Nothing else repeats at all anywhere.")
    assert res.pairs == [] and res.duplication_percent == 0.0


def test_merge_spans():
    assert merge_spans([(5, 10), (0, 3), (8, 12), (12, 14)]) == [(0, 3), (5, 14)]


def test_near_duplicate_not_reported_when_exact_covers_sentence():
    sent = "Solar and wind installations became significantly cheaper because of manufacturing scale."
    res = compare_with_references(f"Intro words here. {sent} Outro words there.", [("r", "R", f"Report. {sent} End.")])
    assert [p.kind for p in res.references[0].passages] == ["exact"]
