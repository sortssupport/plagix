import pytest

from app.engines.citations import analyse, find_dois
from app.providers.base import ProviderSchemaError
from app.providers.copyleaks import new_scan_id, parse_completed, parse_error
from app.providers.gptzero import CATEGORY_AI, CATEGORY_HUMAN, CATEGORY_INCONCLUSIVE, parse_prediction


@pytest.mark.parametrize(
    "cls,expected", [("ai", CATEGORY_AI), ("human", CATEGORY_HUMAN), ("weird", CATEGORY_INCONCLUSIVE), (None, CATEGORY_INCONCLUSIVE)]
)
def test_gptzero_class_mapping(cls, expected):
    r = parse_prediction({"documents": [{"predicted_class": cls}]}, "text")
    assert r["category"] == expected


def test_gptzero_rejects_invalid_probabilities():
    r = parse_prediction({"documents": [{"predicted_class": "ai", "class_probabilities": {"ai": 7, "human": "x"}}]}, "t")
    assert r["class_probabilities"] is None  # never pass through out-of-range values


def test_gptzero_missing_documents():
    with pytest.raises(ProviderSchemaError):
        parse_prediction({"documents": []}, "t")


def test_copyleaks_missing_score_is_schema_error():
    with pytest.raises(ProviderSchemaError):
        parse_completed({"results": {"internet": []}})


def test_copyleaks_categories_and_ordering():
    r = parse_completed({
        "scannedDocument": {"totalWords": 10},
        "results": {
            "internet": [{"id": "a", "title": "A", "matchedWords": 2, "url": "https://a"}],
            "database": [{"id": "b", "title": "B", "matchedWords": 5, "url": "https://ignored"}],
            "score": {"aggregatedScore": 50.0},
        },
    })
    assert [(s.id, s.category, s.url) for s in r["sources"]] == [("b", "copyleaks_database", None), ("a", "web", "https://a")]


def test_copyleaks_scan_id_format():
    import re
    for _ in range(200):
        sid = new_scan_id()
        assert re.fullmatch(r"[a-z0-9]{3,36}", sid) and not re.search(r"g[o0]+gle", sid)


def test_copyleaks_error_message_safe():
    assert parse_error({"error": {"id": "something_new", "message": "internal detail"}}) == "Copyleaks reported a scan error (something_new)."
    assert parse_error("garbage") == "Copyleaks reported a scan error."


def test_find_dois_dedup_and_trailing_punct():
    assert find_dois("See 10.1000/ABC.1. And https://doi.org/10.1000/abc.1, again.") == ["10.1000/abc.1"]


def test_mla_detection():
    text = ("Body text that cites (Smith 23) and (Jones 45-47).\n\nWorks Cited\n\n"
            "Smith, John. The Book Title. Penguin, 2019.\n\nJones, Mary. \"An Article.\" Journal, vol. 2, 2020.")
    a = analyse(text)
    assert a.detected_style == "MLA"
    assert a.references_section_found and len(a.entries) == 2


def test_no_citations():
    a = analyse("Plain text with no citations at all in any form.")
    assert a.detected_style is None and a.entries == [] and a.warnings == []


def test_blank_secrets_are_treated_as_unset(monkeypatch):
    from app.config import Settings

    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "   ")
    s = Settings(_env_file=None)
    assert s.turnstile_secret_key is None and s.groq_api_key is None
