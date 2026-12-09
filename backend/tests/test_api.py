import base64
import json

import httpx

from app.providers.copyleaks import WEBHOOK_TOKEN_HEADER
from tests.conftest import ESSAY, wait_for
from tests.fixtures import make_docx, make_pdf

GPTZERO_OK = {
    "version": "2026-10-07-base",
    "documents": [
        {
            "predicted_class": "mixed",
            "class_probabilities": {"human": 0.1, "ai": 0.2, "mixed": 0.7},
            "confidence_category": "high",
            "result_message": "Our detector is highly confident that the text may include parts written by AI.",
            "sentences": [
                {"sentence": "Photosynthesis is the process by which green plants convert light energy into chemical energy.",
                 "generated_prob": 0.9, "highlight_sentence_for_ai": True},
            ],
        }
    ],
}


def _fast_retries(monkeypatch):
    """Make provider retry backoff instant while still yielding to the event loop."""
    import asyncio

    import app.providers.base as base

    real_sleep = asyncio.sleep

    async def fast_sleep(_seconds):
        await real_sleep(0)

    monkeypatch.setattr(base, "asyncio", type("AsyncioShim", (), {"sleep": staticmethod(fast_sleep)}))


def gptzero_ok(_req):
    return httpx.Response(200, json=GPTZERO_OK)


async def _analyze(client, **body):
    payload = {"text": ESSAY, **body}
    r = await client.post("/api/analyze", json=payload)
    assert r.status_code == 202, r.text
    return r.json()


async def _report(client, job_id):
    r = await client.get(f"/api/reports/{job_id}")
    assert r.status_code == 200
    return r.json()


# ------------------------------------------------------------------ consent / availability


async def test_without_consent_no_external_calls_and_no_scores(build_client, mock_providers):
    client, svc = await build_client(gptzero_api_key="k", copyleaks_email="a@b.c", copyleaks_api_key="x",
                                     public_base_url="https://api.example.com")
    rep = await _analyze(client)
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    rep = await _report(client, rep["job_id"])
    assert rep["plagiarism"]["status"]["state"] == "consent_required"
    assert rep["plagiarism"]["external_similarity_percent"] is None
    assert rep["ai_detection"]["status"]["state"] == "consent_required"
    assert rep["ai_detection"]["category"] is None
    assert rep["duplication"]["status"]["state"] == "completed"
    assert mock_providers.calls == []
    assert any("Incomplete analysis" in w for w in rep["warnings"])


async def test_missing_credentials_reports_unavailable(build_client, mock_providers):
    client, svc = await build_client()
    rep = await _analyze(client, consent={"external_providers": True})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    rep = await _report(client, rep["job_id"])
    assert rep["plagiarism"]["status"]["state"] == "unavailable"
    assert rep["ai_detection"]["status"]["state"] == "unavailable"
    assert rep["ai_detection"]["class_probabilities"] is None
    assert mock_providers.calls == []


# ------------------------------------------------------------------ GPTZero


async def test_gptzero_success_and_independence_from_plagiarism_failure(build_client, mock_providers):
    mock_providers.on("POST", "https://api.gptzero.me/v2/predict/text", gptzero_ok)
    mock_providers.on("POST", "https://id.copyleaks.com", lambda r: httpx.Response(401, json={}))
    client, svc = await build_client(gptzero_api_key="secret-gz", copyleaks_email="a@b.c", copyleaks_api_key="bad",
                                     public_base_url="https://api.example.com")
    rep = await _analyze(client, consent={"external_providers": True})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    rep = await _report(client, rep["job_id"])
    ai = rep["ai_detection"]
    assert ai["status"]["state"] == "completed"
    assert ai["category"] == "Mixed writing patterns"
    assert ai["class_probabilities"] == {"human": 0.1, "ai": 0.2, "mixed": 0.7}
    assert ai["confidence_category"] == "high"
    assert ai["sentences"][0]["start"] == 0 and ai["sentences"][0]["highlighted_as_ai"] is True
    assert ai["sentence_level_schema_verified"] is False
    assert rep["plagiarism"]["status"]["state"] == "failed"
    assert rep["plagiarism"]["external_similarity_percent"] is None
    req = mock_providers.called("https://api.gptzero.me")[0]
    assert req.headers["x-api-key"] == "secret-gz"
    assert json.loads(req.content) == {"document": job.text}


async def test_gptzero_invalid_key(build_client, mock_providers):
    mock_providers.on("POST", "https://api.gptzero.me", lambda r: httpx.Response(403, json={}))
    client, svc = await build_client(gptzero_api_key="bad")
    rep = await _analyze(client, consent={"external_providers": True}, checks={"plagiarism": False})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    ai = (await _report(client, rep["job_id"]))["ai_detection"]
    assert ai["status"]["state"] == "failed"
    assert "rejected" in ai["status"]["message"]
    assert "bad" not in json.dumps(ai)


async def test_gptzero_rate_limited_retries_then_fails(build_client, mock_providers, monkeypatch):
    _fast_retries(monkeypatch)
    mock_providers.on("POST", "https://api.gptzero.me", lambda r: httpx.Response(429, json={"code": "out_of_credits"}))
    client, svc = await build_client(gptzero_api_key="k")
    rep = await _analyze(client, consent={"external_providers": True}, checks={"plagiarism": False})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    assert job.ai_detection.status.state == "failed"
    assert len(mock_providers.called("https://api.gptzero.me")) == 3


async def test_gptzero_timeout(build_client, mock_providers, monkeypatch):
    _fast_retries(monkeypatch)

    def boom(_req):
        raise httpx.ReadTimeout("timeout")

    mock_providers.on("POST", "https://api.gptzero.me", boom)
    client, svc = await build_client(gptzero_api_key="k")
    rep = await _analyze(client, consent={"external_providers": True}, checks={"plagiarism": False})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    assert job.ai_detection.status.state == "failed"
    assert "in time" in job.ai_detection.status.message


async def test_gptzero_unexpected_schema_is_failure_not_guess(build_client, mock_providers):
    mock_providers.on("POST", "https://api.gptzero.me", lambda r: httpx.Response(200, json={"unexpected": True}))
    client, svc = await build_client(gptzero_api_key="k")
    rep = await _analyze(client, consent={"external_providers": True}, checks={"plagiarism": False})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    assert job.ai_detection.status.state == "failed"
    assert job.ai_detection.category is None


# ------------------------------------------------------------------ Copyleaks


def _copyleaks_mocks(mock_providers, submitted):
    mock_providers.on("POST", "https://id.copyleaks.com/v3/account/login/api", lambda r: httpx.Response(
        200, json={"access_token": "tok", ".issued": "2026-12-09T00:00:00+00:00", ".expires": "2099-12-11T00:00:00+00:00"}))

    def submit(req):
        submitted.append(req)
        return httpx.Response(201)

    mock_providers.on("PUT", "https://api.copyleaks.com/v3/scans/submit/file/", submit)
    mock_providers.on("POST", "https://api.copyleaks.com/v3/downloads/", lambda r: httpx.Response(204))


async def test_copyleaks_full_flow(build_client, mock_providers):
    submitted = []
    _copyleaks_mocks(mock_providers, submitted)
    client, svc = await build_client(copyleaks_email="a@b.c", copyleaks_api_key="key",
                                     public_base_url="https://api.example.com")
    rep = await _analyze(client, consent={"external_providers": True}, checks={"ai_detection": False})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: submitted)
    body = json.loads(submitted[0].content)
    assert submitted[0].headers["authorization"] == "Bearer tok"
    assert base64.b64decode(body["base64"]).decode() == job.text
    secret = body["properties"]["developerPayload"]
    scan_id = job.copyleaks_scan_id
    assert body["properties"]["webhooks"]["status"] == f"https://api.example.com/api/webhooks/copyleaks/{{STATUS}}/{scan_id}"
    assert body["properties"]["webhooks"]["statusHeaders"] == [[WEBHOOK_TOKEN_HEADER, secret]]
    assert body["properties"]["indexing"] == {"copyleaksDb": False}
    assert body["properties"]["expiration"] == 1
    assert (await _report(client, job.id))["plagiarism"]["status"]["state"] == "pending"

    completed = {
        "status": 0,
        "developerPayload": secret,
        "scannedDocument": {"scanId": scan_id, "totalWords": 80, "totalExcluded": 0, "credits": 1},
        "results": {
            "internet": [{"id": "r1", "title": "Plant biology", "introduction": "intro", "matchedWords": 15,
                          "url": "https://example.org/plants"}],
            "database": [], "batch": [], "repositories": [],
            "score": {"identicalWords": 15, "minorChangedWords": 0, "relatedMeaningWords": 0, "aggregatedScore": 18.75},
        },
    }
    url = f"/api/webhooks/copyleaks/completed/{scan_id}"
    # forged webhooks rejected
    assert (await client.post(url, json=completed)).status_code == 401
    assert (await client.post(url, json=completed, headers={WEBHOOK_TOKEN_HEADER: "wrong"})).status_code == 401
    bad_payload = {**completed, "developerPayload": "wrong"}
    assert (await client.post(url, json=bad_payload, headers={WEBHOOK_TOKEN_HEADER: secret})).status_code == 401
    assert (await client.post("/api/webhooks/copyleaks/completed/sdoesnotexist", json=completed,
                              headers={WEBHOOK_TOKEN_HEADER: secret})).status_code == 404

    r = await client.post(url, json=completed, headers={WEBHOOK_TOKEN_HEADER: secret})
    assert r.status_code == 204
    rep = await _report(client, job.id)
    p = rep["plagiarism"]
    assert p["status"]["state"] == "completed"
    assert p["external_similarity_percent"] == 18.75
    assert p["sources"][0]["url"] == "https://example.org/plants"
    assert p["sources"][0]["retrieval"] == "passages_pending"
    assert rep["completed"] is False  # passages still pending
    export_req = mock_providers.called("https://api.copyleaks.com/v3/downloads/")[0]
    exp = json.loads(export_req.content)
    assert exp["results"][0]["endpoint"] == f"https://api.example.com/api/webhooks/copyleaks/export/{scan_id}/result/r1"

    result = {"statistics": {"identical": 15, "minorChanges": 0, "relatedMeaning": 0},
              "text": {"comparison": {
                  "identical": {"source": {"chars": {"starts": [0], "lengths": [10]}},
                                "suspected": {"chars": {"starts": [0, 99999], "lengths": [95, 5]}}},
                  "minorChanges": {"source": {"chars": {"starts": [], "lengths": []}},
                                   "suspected": {"chars": {"starts": [], "lengths": []}}},
                  "relatedMeaning": {"source": {"chars": {"starts": [], "lengths": []}},
                                     "suspected": {"chars": {"starts": [], "lengths": []}}}}}}
    r = await client.post(f"/api/webhooks/copyleaks/export/{scan_id}/result/r1", json=result,
                          headers={WEBHOOK_TOKEN_HEADER: secret})
    assert r.status_code == 204
    r = await client.post(f"/api/webhooks/copyleaks/export/{scan_id}/completed", json={},
                          headers={WEBHOOK_TOKEN_HEADER: secret})
    assert r.status_code == 204
    rep = await _report(client, job.id)
    hl = rep["plagiarism"]["highlights"]
    assert hl == [{"start": 0, "end": 95, "kind": "identical", "source_id": "r1"}]  # out-of-range span dropped
    assert rep["plagiarism"]["sources"][0]["retrieval"] == "passages_retrieved"
    assert rep["completed"] is True

    # duplicate delivery is idempotent
    assert (await client.post(url, json=completed, headers={WEBHOOK_TOKEN_HEADER: secret})).status_code == 204


async def test_copyleaks_error_webhook(build_client, mock_providers):
    submitted = []
    _copyleaks_mocks(mock_providers, submitted)
    client, svc = await build_client(copyleaks_email="a@b.c", copyleaks_api_key="key",
                                     public_base_url="https://api.example.com")
    rep = await _analyze(client, consent={"external_providers": True}, checks={"ai_detection": False})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: submitted)
    secret = json.loads(submitted[0].content)["properties"]["developerPayload"]
    r = await client.post(f"/api/webhooks/copyleaks/error/{job.copyleaks_scan_id}",
                          json={"status": 1, "developerPayload": secret,
                                "error": {"type": "payment_error", "id": "insufficient_credits", "code": 1, "message": "x"}},
                          headers={WEBHOOK_TOKEN_HEADER: secret})
    assert r.status_code == 204
    p = (await _report(client, job.id))["plagiarism"]
    assert p["status"]["state"] == "failed"
    assert p["status"]["message"] == "Copyleaks account has insufficient credits."
    assert p["external_similarity_percent"] is None


async def test_copyleaks_scan_timeout(build_client, mock_providers):
    submitted = []
    _copyleaks_mocks(mock_providers, submitted)
    client, svc = await build_client(copyleaks_email="a@b.c", copyleaks_api_key="key",
                                     public_base_url="https://api.example.com", copyleaks_scan_timeout_seconds=0)
    rep = await _analyze(client, consent={"external_providers": True}, checks={"ai_detection": False})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.plagiarism.status.state == "timeout")


async def test_copyleaks_requires_https_public_url(build_client, mock_providers):
    client, svc = await build_client(copyleaks_email="a@b.c", copyleaks_api_key="key", public_base_url="http://insecure")
    rep = await _analyze(client, consent={"external_providers": True}, checks={"ai_detection": False})
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    assert job.plagiarism.status.state == "unavailable"
    assert mock_providers.calls == []


# ------------------------------------------------------------------ local modules


async def test_local_similarity_with_reference(build_client):
    client, svc = await build_client()
    rep = await _analyze(client, references=[{"title": "Textbook", "text": ESSAY.split(". ", 2)[2]}])
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    ls = (await _report(client, job.id))["local_similarity"]
    assert ls["status"]["state"] == "completed"
    assert 40 < ls["similarity_percent"] < 80
    assert ls["references"][0]["passages"]


async def test_duplicate_endpoint(build_client):
    client, _ = await build_client()
    r = await client.post("/api/duplicate/check", json={"text": ESSAY + "\n\n" + ESSAY})
    assert r.status_code == 200
    assert r.json()["duplication"]["duplication_percent"] == 50.0


async def test_citations_with_crossref(build_client, mock_providers):
    mock_providers.on("GET", "https://api.crossref.org/works/10.1000/xyz123", lambda r: httpx.Response(200, json={
        "message": {"DOI": "10.1000/xyz123", "title": ["Plant energy"], "author": [{"family": "Smith", "given": "J"}],
                    "issued": {"date-parts": [[2020]]}}}))
    mock_providers.on("GET", "https://api.crossref.org/works/10.1000/missing", lambda r: httpx.Response(404))
    client, _ = await build_client()
    text = (ESSAY + " Plants matter (Smith, 2020). Also see (Jones, 2019).\n\nReferences\n\n"
            "Smith, J. (2020). Plant energy. Journal of Botany, 4(2), 1-10. https://doi.org/10.1000/xyz123\n\n"
            "Brown, K. (2018). Missing work. Press. doi:10.1000/missing")
    r = await client.post("/api/citations/check", json={"text": text, "consent": {"external_providers": True}})
    c = r.json()["citations"]
    assert c["detected_style"] == "APA"
    assert c["references_section_found"]
    ver = {e["doi"]: e["verification"] for e in c["entries"]}
    assert ver == {"10.1000/xyz123": "verified", "10.1000/missing": "not_found"}
    assert any("Jones" in w for w in c["warnings"])
    assert any("Brown" in w for w in c["warnings"])


async def test_grammar_local_only_without_provider(build_client):
    client, _ = await build_client()
    r = await client.post("/api/grammar/check", json={"text": ESSAY + " This is is a repeated word example."})
    g = r.json()["grammar"]
    assert g["status"]["state"] == "completed"
    assert "LanguageTool is not configured" in g["status"]["message"] or "consent" in g["status"]["message"]
    assert any(i["rule_id"] == "PLAGIX_REPEATED_WORD" for i in g["issues"])
    assert g["readability"]["flesch_reading_ease"] is not None


async def test_grammar_languagetool(build_client, mock_providers):
    mock_providers.on("POST", "https://lt.example.com/v2/check", lambda r: httpx.Response(200, json={"matches": [
        {"message": "Possible spelling mistake", "offset": 0, "length": 14, "replacements": [{"value": "Photosynthesis"}],
         "rule": {"id": "MORFOLOGIK", "category": {"name": "Typos"}}}]}))
    client, _ = await build_client(languagetool_api_url="https://lt.example.com")
    r = await client.post("/api/grammar/check", json={"text": ESSAY, "consent": {"external_providers": True}})
    g = r.json()["grammar"]
    assert g["issues"][0]["source"] == "languagetool" and g["issues"][0]["category"] == "Typos"


# ------------------------------------------------------------------ documents


async def test_upload_pdf_and_docx(build_client):
    client, _ = await build_client()
    r = await client.post("/api/documents/extract", files={"file": ("a.pdf", make_pdf([ESSAY[:90]]), "application/pdf")})
    assert r.status_code == 200 and r.json()["detected_type"] == "pdf"
    r = await client.post("/api/documents/upload", files={"file": ("a.docx", make_docx([ESSAY]), "application/octet-stream")})
    assert r.status_code == 200 and r.json()["text"] == ESSAY and r.json()["stats"]["words"] > 50


async def test_upload_rejections(build_client):
    client, _ = await build_client(max_upload_bytes=1000)
    r = await client.post("/api/documents/extract", files={"file": ("big.txt", b"a " * 600, "text/plain")})
    assert r.status_code == 413
    r = await client.post("/api/documents/extract", files={"file": ("x.exe", b"MZ\x90\x00" * 50, "application/pdf")})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "unsupported_type"


# ------------------------------------------------------------------ security


async def test_input_validation(build_client):
    client, _ = await build_client()
    r = await client.post("/api/analyze", json={"text": "too short"})
    assert r.status_code == 422
    r = await client.post("/api/analyze", json={"text": "x" * 200_000})
    assert r.status_code == 413
    secret_text = "SENSITIVE-STUDENT-ESSAY " * 30
    r = await client.post("/api/analyze", json={"text": secret_text, "references": "not-a-list"})
    assert r.status_code == 422 and "SENSITIVE" not in r.text


async def test_rate_limit(build_client):
    client, _ = await build_client(rate_limit_per_minute=2)
    codes = [(await client.post("/api/analyze", json={"text": ESSAY})).status_code for _ in range(3)]
    assert codes == [202, 202, 429]


async def test_internal_api_key(build_client):
    client, _ = await build_client(internal_api_key="s3cret")
    assert (await client.post("/api/analyze", json={"text": ESSAY})).status_code == 401
    assert (await client.post("/api/analyze", json={"text": ESSAY}, headers={"X-API-Key": "s3cret"})).status_code == 202
    assert (await client.get("/api/health")).status_code == 200
    # webhooks use per-scan secrets, not the internal key
    assert (await client.post("/api/webhooks/copyleaks/completed/sabc", json={})).status_code == 404


async def test_secrets_never_exposed(build_client):
    client, _ = await build_client(gptzero_api_key="GZ-SECRET", copyleaks_api_key="CL-SECRET", copyleaks_email="a@b.c",
                                   internal_api_key="INT-SECRET")
    r = await client.get("/api/health/providers", headers={"X-API-Key": "INT-SECRET"})
    assert r.status_code == 200
    for s in ("GZ-SECRET", "CL-SECRET", "INT-SECRET"):
        assert s not in r.text


async def test_unknown_job_and_bad_ids(build_client):
    client, _ = await build_client()
    assert (await client.get("/api/reports/" + "0" * 32)).status_code == 404
    assert (await client.get("/api/reports/../../etc")).status_code == 404


async def test_pdf_report_and_delete(build_client):
    client, svc = await build_client()
    rep = await _analyze(client)
    job = await svc.store.get(rep["job_id"])
    await wait_for(lambda: job.completed)
    r = await client.get(f"/api/reports/{job.id}/pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    assert (await client.delete(f"/api/reports/{job.id}")).status_code == 204
    assert (await client.get(f"/api/reports/{job.id}")).status_code == 404


async def test_security_headers(build_client):
    client, _ = await build_client()
    r = await client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
