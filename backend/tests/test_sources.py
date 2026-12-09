"""Search-based plagiarism check (Tavily + OpenAlex + local comparison). All HTTP is mocked."""

import json

import httpx

from app.engines.sources import MAX_QUERY_WORDS, select_queries
from app.providers.openalex import rebuild_abstract
from tests.conftest import ESSAY, wait_for
from tests.test_api import _analyze, _fast_retries, _report

TAVILY = "https://api.tavily.com"
OPENALEX = "https://api.openalex.org/works"
COPIED = (
    "During this process, carbon dioxide and water are transformed into glucose and oxygen. "
    "The light-dependent reactions take place in the thylakoid membranes of the chloroplast."
)
KEYS = dict(
    enable_tavily_search=True,
    tavily_api_key="tvly-test-secret-123",
    enable_openalex=True,
    openalex_api_key="oa-test-secret-456",
)
CHECKS = {"plagiarism": True, "ai_detection": False, "duplicate": False, "grammar": False, "citations": False}


def tavily_usage(used=0):
    return lambda _r: httpx.Response(200, json={"account": {"current_plan": "Researcher", "plan_usage": used, "plan_limit": 1000}})


def tavily_page(raw):
    def h(_req):
        return httpx.Response(
            200,
            json={
                "query": "q",
                "results": [
                    {"title": "Biology notes", "url": "https://example.org/bio", "content": "snippet", "score": 0.9, "raw_content": raw},
                    {"title": "Unrelated", "url": "https://example.com/other", "content": "Cats sleep a lot.", "score": 0.2, "raw_content": "Cats sleep a lot."},
                ],
                "usage": {"credits": 1},
                "response_time": 1.0,
            },
        )

    return h


def inverted(text):
    inv = {}
    for i, w in enumerate(text.split()):
        inv.setdefault(w, []).append(i)
    return inv


def openalex_work(abstract):
    return lambda _r: httpx.Response(
        200,
        json={
            "meta": {"count": 1},
            "results": [
                {
                    "id": "https://openalex.org/W1",
                    "doi": "https://doi.org/10.1234/photo.2020",
                    "display_name": "Photosynthesis in plants",
                    "publication_year": 2020,
                    "authorships": [{"author": {"display_name": "A. Botanist"}}],
                    "abstract_inverted_index": inverted(abstract),
                    "primary_location": {"landing_page_url": "https://journal.example/photo"},
                }
            ],
        },
    )


async def _run(client, consent=True):
    job = await _analyze(client, checks=CHECKS, consent={"external_providers": consent})
    await wait_for(lambda: True)
    return job["job_id"]


async def _final(client, job_id):
    import asyncio

    for _ in range(150):
        rep = await _report(client, job_id)
        if rep["plagiarism"]["status"]["state"] != "pending":
            return rep
        await asyncio.sleep(0.02)
    raise AssertionError("plagiarism did not finish")


# ------------------------------------------------------------------ unit


def test_select_queries_spreads_and_limits():
    qs, n = select_queries(ESSAY, 3)
    assert n == 5 and len(qs) == 3
    assert all(len(q.split()) <= MAX_QUERY_WORDS for q in qs)
    assert all(q.split()[0] in ESSAY for q in qs)


def test_select_queries_skips_short_and_reference_like():
    text = "Short one. Smith, J. (2020). A long reference title about plants https://doi.org/10.1/x here now."
    assert select_queries(text, 5)[0] == []


def test_rebuild_abstract():
    assert rebuild_abstract({"world": [1], "hello": [0]}) == "hello world"
    assert rebuild_abstract(None) == ""


# ------------------------------------------------------------------ end to end (mocked)


async def test_web_and_academic_matches_are_found(build_client, mock_providers):
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage())
    mock_providers.on("POST", TAVILY + "/search", tavily_page("Intro text. " + COPIED + " Other text."))
    mock_providers.on("GET", OPENALEX, openalex_work("Plants are essential. Understanding these steps helps explain why plants are essential for life on Earth."))
    client, _ = await build_client(**KEYS)
    rep = await _final(client, await _run(client))
    p = rep["plagiarism"]
    assert p["status"]["state"] == "completed", p["status"]
    assert p["method"] == "search_compare"
    assert p["status"]["provider"] == "tavily+openalex"
    web = [s for s in p["sources"] if s["category"] == "web"]
    acad = [s for s in p["sources"] if s["category"] == "academic"]
    assert [s["url"] for s in web] == ["https://example.org/bio"]  # the unrelated page is not reported
    assert acad and acad[0]["doi"] == "10.1234/photo.2020" and acad[0]["year"] == 2020
    assert web[0]["matches"] and all(m["source_excerpt"] for m in web[0]["matches"])
    assert web[0]["matches"][0]["kind"] == "identical"
    # Every highlighted span is real text of the document that appears in the source.
    for h in p["highlights"]:
        assert ESSAY[h["start"] : h["end"]].lower() in (COPIED + " understanding these steps helps explain why plants are essential for life on earth.").lower()
    assert 0 < p["external_similarity_percent"] <= 100
    assert p["academic_similarity_percent"] > 0
    assert p["identical_words"] > 0 and p["identical_words"] + p["minor_changed_words"] <= p["total_words_scanned"]
    cov = p["coverage"]
    assert cov["web_searches"] >= 1 and cov["academic_searches"] >= 1 and cov["candidates_compared"] == 3


async def test_only_sentence_queries_leave_the_server(build_client, mock_providers):
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage())
    mock_providers.on("POST", TAVILY + "/search", tavily_page(COPIED))
    mock_providers.on("GET", OPENALEX, openalex_work("unrelated abstract words here"))
    client, _ = await build_client(**KEYS)
    rep = await _final(client, await _run(client))
    searches = mock_providers.called(TAVILY + "/search")
    assert 1 <= len(searches) <= 6
    for r in searches:
        body = json.loads(r.content)
        assert body["search_depth"] == "basic" and body["include_raw_content"] == "text"
        assert len(body["query"].split()) <= MAX_QUERY_WORDS
        assert ESSAY not in body["query"]
        assert r.headers["authorization"] == "Bearer tvly-test-secret-123"
    for r in mock_providers.called(OPENALEX):
        assert ESSAY not in str(r.url)
    blob = json.dumps(rep)
    assert "tvly-test-secret-123" not in blob and "oa-test-secret-456" not in blob


async def test_no_matching_sources_reports_zero_with_no_sources(build_client, mock_providers):
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage())
    mock_providers.on("POST", TAVILY + "/search", tavily_page("Completely different content about astronomy and stars."))
    client, _ = await build_client(**{**KEYS, "enable_openalex": False})
    rep = await _final(client, await _run(client))
    p = rep["plagiarism"]
    assert p["status"]["state"] == "completed"
    assert p["external_similarity_percent"] == 0 and p["sources"] == [] and p["highlights"] == []
    assert p["academic_similarity_percent"] is None
    assert p["coverage"]["academic_state"] == "unavailable"


async def test_no_consent_means_no_search(build_client, mock_providers):
    client, _ = await build_client(**KEYS)
    rep = await _final(client, await _run(client, consent=False))
    assert rep["plagiarism"]["status"]["state"] == "consent_required"
    assert mock_providers.calls == []


async def test_nothing_configured_is_unavailable(build_client, mock_providers):
    client, _ = await build_client()
    rep = await _final(client, await _run(client))
    p = rep["plagiarism"]
    assert p["status"]["state"] == "unavailable"
    assert p["external_similarity_percent"] is None and mock_providers.calls == []


async def test_invalid_tavily_key_fails_without_score(build_client, mock_providers, monkeypatch):
    _fast_retries(monkeypatch)
    mock_providers.on("GET", TAVILY + "/usage", lambda _r: httpx.Response(401, json={"detail": {"error": "bad key"}}))
    mock_providers.on("POST", TAVILY + "/search", lambda _r: httpx.Response(401, json={"detail": {"error": "bad key"}}))
    client, _ = await build_client(**{**KEYS, "enable_openalex": False})
    rep = await _final(client, await _run(client))
    p = rep["plagiarism"]
    assert p["status"]["state"] == "failed"
    assert "rejected the configured API key" in p["status"]["message"]
    assert p["external_similarity_percent"] is None


async def test_tavily_failure_still_reports_academic_results(build_client, mock_providers, monkeypatch):
    _fast_retries(monkeypatch)
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage())
    mock_providers.on("POST", TAVILY + "/search", lambda _r: httpx.Response(503))
    mock_providers.on("GET", OPENALEX, openalex_work(COPIED))
    client, _ = await build_client(**KEYS)
    rep = await _final(client, await _run(client))
    p = rep["plagiarism"]
    assert p["status"]["state"] == "completed"
    assert "web searches failed" in p["status"]["message"]
    assert p["coverage"]["web_state"] == "failed"
    assert [s["category"] for s in p["sources"]] == ["academic"]


async def test_monthly_credit_limit_blocks_tavily(build_client, mock_providers):
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage(used=1000))
    client, _ = await build_client(**{**KEYS, "enable_openalex": False})
    rep = await _final(client, await _run(client))
    p = rep["plagiarism"]
    assert p["status"]["state"] == "unavailable"
    assert "credit limit" in p["status"]["message"]
    assert mock_providers.called(TAVILY + "/search") == []


async def test_credit_limit_caps_number_of_searches(build_client, mock_providers):
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage(used=998))
    mock_providers.on("POST", TAVILY + "/search", tavily_page(COPIED))
    client, _ = await build_client(**{**KEYS, "enable_openalex": False})
    rep = await _final(client, await _run(client))
    assert len(mock_providers.called(TAVILY + "/search")) == 2
    assert rep["plagiarism"]["status"]["state"] == "completed"


async def test_malformed_tavily_response_fails(build_client, mock_providers):
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage())
    mock_providers.on("POST", TAVILY + "/search", lambda _r: httpx.Response(200, json={"oops": True}))
    client, _ = await build_client(**{**KEYS, "enable_openalex": False})
    rep = await _final(client, await _run(client))
    assert rep["plagiarism"]["status"]["state"] == "failed"
    assert rep["plagiarism"]["sources"] == []


async def test_pdf_lists_search_sources(build_client, mock_providers):
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage())
    mock_providers.on("POST", TAVILY + "/search", tavily_page(COPIED))
    client, _ = await build_client(**{**KEYS, "enable_openalex": False})
    job_id = await _run(client)
    await _final(client, job_id)
    r = await client.get(f"/api/reports/{job_id}/pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


async def test_provider_urls_with_keys_and_text_are_never_logged(build_client, mock_providers, caplog):
    import logging

    caplog.set_level(logging.DEBUG)
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage())
    mock_providers.on("POST", TAVILY + "/search", tavily_page(COPIED))
    mock_providers.on("GET", OPENALEX, openalex_work(COPIED))
    client, _ = await build_client(**KEYS)
    await _final(client, await _run(client))
    assert mock_providers.called(OPENALEX)
    logged = "\n".join(r.getMessage() for r in caplog.records)
    assert "oa-test-secret-456" not in logged and "tvly-test-secret-123" not in logged
    assert "carbon dioxide" not in logged and "Photosynthesis" not in logged


async def test_paid_providers_stay_off_without_enable_flags(build_client, mock_providers):
    """Keys alone never activate paid services: ENABLE_COPYLEAKS / ENABLE_GPTZERO must be true."""
    client, svc = await build_client(
        **KEYS, copyleaks_email="a@b.c", copyleaks_api_key="paid-key", gptzero_api_key="paid-gz",
        public_base_url="https://api.example.org", enable_copyleaks=False, enable_gptzero=False,
    )
    assert "ENABLE_COPYLEAKS" in svc.copyleaks.availability_problem()
    assert not svc.gptzero.configured
    mock_providers.on("GET", TAVILY + "/usage", tavily_usage())
    mock_providers.on("POST", TAVILY + "/search", tavily_page(COPIED))
    mock_providers.on("GET", OPENALEX, openalex_work(COPIED))
    job = await _analyze(client, checks={**CHECKS, "ai_detection": True}, consent={"external_providers": True})
    rep = await _final(client, job["job_id"])
    assert rep["plagiarism"]["status"]["provider"] == "tavily+openalex"
    assert rep["ai_detection"]["status"]["state"] == "unavailable"
    assert "No validated AI detector" in rep["ai_detection"]["status"]["message"]
    assert not [c for c in mock_providers.calls if "copyleaks" in str(c.url) or "gptzero" in str(c.url)]
