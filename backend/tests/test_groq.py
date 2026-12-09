import json

import httpx

from app.engines import assist
from tests.conftest import ESSAY, wait_for
from tests.test_api import _fast_retries

GROQ = "https://api.groq.com/openai/v1"
KEY = "gsk_TEST_SECRET_VALUE"
UNFLAGGED_SENTENCE = "Understanding these steps helps explain why plants are essential for life on Earth."
TEXT = ESSAY + " This is is a repeated word example sentence here."
ENABLED = dict(enable_groq=True, groq_api_key=KEY, groq_model="openai/gpt-oss-20b")


def ok(content="Plain explanation.", finish="stop"):
    return lambda req: httpx.Response(
        200,
        json={
            "id": "chatcmpl-1", "object": "chat.completion", "created": 1, "model": "openai/gpt-oss-20b",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": finish}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 40, "total_tokens": 160},
            "x_groq": {"id": "req_1"},
        },
        headers={"x-ratelimit-remaining-requests": "999", "x-ratelimit-remaining-tokens": "7800"},
    )


async def _job(client, svc, text=TEXT):
    r = await client.post("/api/analyze", json={"text": text, "checks": {"grammar": True}})
    job = await svc.store.get(r.json()["job_id"])
    await wait_for(lambda: job.completed)
    return job


async def _explain(client, job_id, feature="findings", consent=True):
    r = await client.post("/api/groq/explain", json={"job_id": job_id, "feature": feature,
                                                     "consent": {"send_excerpts_to_groq": consent}})
    assert r.status_code == 200, r.text
    return r.json()


async def test_valid_response_grounded_and_labelled(build_client, mock_providers):
    mock_providers.on("POST", f"{GROQ}/chat/completions", ok())
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id, "improvements")
    assert res["state"] == "completed" and res["text"] == "Plain explanation."
    assert "not an AI-authorship detector" in res["label"]
    assert res["prompt_tokens"] == 120 and res["model"] == "openai/gpt-oss-20b"
    req = mock_providers.called(f"{GROQ}/chat/completions")[0]
    assert req.headers["authorization"] == f"Bearer {KEY}"
    body = json.loads(req.content)
    assert body["model"] == "openai/gpt-oss-20b" and body["messages"][0]["role"] == "system"
    assert "max_completion_tokens" in body and "max_tokens" not in body
    # minimal excerpts only: a flagged span is sent, the full document is not
    assert "is is" in body["messages"][1]["content"]
    assert UNFLAGGED_SENTENCE not in body["messages"][1]["content"]
    # cached: second request does not call Groq again
    await _explain(client, job.id, "improvements")
    assert len(mock_providers.called(f"{GROQ}/chat/completions")) == 1
    assert svc.groq.last_rate_limit["x-ratelimit-remaining-requests"] == "999"


async def test_findings_send_no_document_text(build_client, mock_providers):
    mock_providers.on("POST", f"{GROQ}/chat/completions", ok())
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    await _explain(client, job.id, "findings")
    sent = mock_providers.called(f"{GROQ}/chat/completions")[0].content.decode()
    assert "Photosynthesis is the process" not in sent


async def test_disabled_makes_no_call(build_client, mock_providers):
    client, svc = await build_client(groq_api_key=KEY, groq_model="openai/gpt-oss-20b")  # enable_groq default False
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    assert res["state"] == "disabled" and "ENABLE_GROQ=false" in res["message"] and res["text"] is None
    status = (await client.get("/api/providers/groq/status")).json()
    assert status["enabled"] is False and status["ok"] is False
    assert mock_providers.calls == []


async def test_missing_key(build_client, mock_providers):
    client, svc = await build_client(enable_groq=True, groq_model="openai/gpt-oss-20b")
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    assert res["state"] == "unavailable" and "GROQ_API_KEY" in res["message"]
    assert mock_providers.calls == []


async def test_consent_required(build_client, mock_providers):
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id, "improvements", consent=False)
    assert res["state"] == "consent_required" and "words of flagged excerpts" in res["message"]
    assert mock_providers.calls == []


async def test_not_applicable_without_matches(build_client, mock_providers):
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id, "matches")
    assert res["state"] == "not_applicable"
    assert mock_providers.calls == []


async def test_invalid_key(build_client, mock_providers):
    mock_providers.on("POST", f"{GROQ}/chat/completions",
                      lambda r: httpx.Response(401, json={"error": {"message": "Invalid API Key", "type": "invalid_request_error"}}))
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    assert res["state"] == "failed" and res["message"] == "Groq rejected the configured API key."


async def test_invalid_model(build_client, mock_providers):
    mock_providers.on("POST", f"{GROQ}/chat/completions", lambda r: httpx.Response(
        404, json={"error": {"message": "The model `x` does not exist", "type": "invalid_request_error"}}))
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    assert res["state"] == "failed" and "GROQ_MODEL" in res["message"]


async def test_rate_limit_retries_then_fails(build_client, mock_providers, monkeypatch):
    _fast_retries(monkeypatch)
    mock_providers.on("POST", f"{GROQ}/chat/completions",
                      lambda r: httpx.Response(429, json={"error": {"message": "Rate limit reached"}}, headers={"retry-after": "1"}))
    client, svc = await build_client(**ENABLED, groq_max_retries=2)
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    assert res["state"] == "failed" and "rate-limited" in res["message"]
    assert len(mock_providers.called(f"{GROQ}/chat/completions")) == 3


async def test_timeout(build_client, mock_providers, monkeypatch):
    _fast_retries(monkeypatch)

    def boom(_):
        raise httpx.ReadTimeout("t")

    mock_providers.on("POST", f"{GROQ}/chat/completions", boom)
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    assert res["state"] == "failed" and "in time" in res["message"]


async def test_server_error(build_client, mock_providers, monkeypatch):
    _fast_retries(monkeypatch)
    mock_providers.on("POST", f"{GROQ}/chat/completions", lambda r: httpx.Response(503, json={}))
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    assert res["state"] == "failed" and "503" in res["message"]


async def test_malformed_response(build_client, mock_providers):
    mock_providers.on("POST", f"{GROQ}/chat/completions", lambda r: httpx.Response(200, json={"choices": []}))
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    assert res["state"] == "failed" and res["text"] is None


async def test_hallucinated_links_numbers_and_ai_claims_removed(build_client, mock_providers):
    mock_providers.on("POST", f"{GROQ}/chat/completions", ok(
        "See https://fake.example.com/paper and doi 10.9999/made.up. Similarity is 87%. "
        "The text was likely AI-generated."))
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    res = await _explain(client, job.id)
    t = res["text"]
    assert "fake.example.com" not in t and "10.9999" not in t and "87%" not in t
    assert "AI-generated" not in t
    assert len(res["warnings"]) == 4


async def test_summary_stored_in_report_and_pdf(build_client, mock_providers):
    mock_providers.on("POST", f"{GROQ}/chat/completions", ok("Neutral summary of the analysis."))
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    r = await client.post("/api/groq/summarize", json={"job_id": job.id, "consent": {"send_excerpts_to_groq": True}})
    assert r.json()["state"] == "completed"
    rep = (await client.get(f"/api/reports/{job.id}")).json()
    assert rep["assisted"]["report_summary"]["text"] == "Neutral summary of the analysis."
    pdf = await client.get(f"/api/reports/{job.id}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


async def test_status_deep_checks_model(build_client, mock_providers):
    mock_providers.on("GET", f"{GROQ}/models", lambda r: httpx.Response(200, json={"object": "list", "data": [
        {"id": "openai/gpt-oss-20b", "active": True}, {"id": "old-model", "active": False}]}))
    client, svc = await build_client(**ENABLED, internal_api_key="INT")
    st = (await client.get("/api/providers/groq/status?deep=true", headers={"X-API-Key": "INT"})).json()
    assert st["model_available"] is True and st["ok"] is True


async def test_secret_never_exposed(build_client, mock_providers):
    mock_providers.on("POST", f"{GROQ}/chat/completions", lambda r: httpx.Response(401, json={"error": {"message": f"bad key {KEY}"}}))
    client, svc = await build_client(**ENABLED)
    job = await _job(client, svc)
    texts = [json.dumps(await _explain(client, job.id)),
             (await client.get("/api/providers/groq/status")).text,
             (await client.get(f"/api/reports/{job.id}")).text]
    assert all(KEY not in t for t in texts)


async def test_invalid_request_validation(build_client):
    client, _ = await build_client(**ENABLED)
    r = await client.post("/api/groq/explain", json={"job_id": "not-a-job", "feature": "findings"})
    assert r.status_code == 422
    r = await client.post("/api/groq/explain", json={"job_id": "a" * 32, "feature": "ai_probability"})
    assert r.status_code == 422


def test_excerpt_budget_respected():
    class J:  # minimal stand-in
        pass
    from app.models import GrammarIssue, GrammarResult, ProviderStatus, State, DocumentInfo
    j = J()
    j.text = "word " * 2000
    j.document = DocumentInfo(name="d", words=2000, characters=10000, characters_no_spaces=8000, sentences=1, paragraphs=1)
    j.duplication = None
    j.grammar = GrammarResult(
        status=ProviderStatus(module="grammar", provider="x", state=State.COMPLETED),
        issues=[GrammarIssue(start=i * 300, end=i * 300 + 290, message="m", category="c", source="local") for i in range(10)],
    )
    fs = assist.build_facts(j, "improvements", max_words=100)
    assert fs.excerpt_words <= 100


def test_markdown_emphasis_stripped():
    fs = assist.FactSet(facts={"x": 1})
    out, warnings = assist.validate_output("* **Duplication** – *Tip:* fix it", fs)
    assert out == "- Duplication – Tip: fix it" and warnings == []
