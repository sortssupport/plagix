"""Groq AI-assisted explanation endpoints. Consent-gated; grounded in completed results only."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.deps import get_job, get_services, internal_auth, rate_limited
from app.engines import assist
from app.jobs import Job
from app.models import AssistedText, AssistRequest, SummarizeRequest
from app.providers.base import ProviderError, ProviderUnavailable
from app.services import Services

router = APIRouter(prefix="/api", dependencies=[Depends(internal_auth)])
log = logging.getLogger("plagix.groq")

MAX_CALLS_PER_JOB = 12


@router.get("/providers/groq/status")
async def groq_status(request: Request, deep: bool = False):
    """Public-safe status. `deep=true` (model availability check) requires INTERNAL_API_KEY to be configured."""
    svc = get_services(request)
    return await svc.groq.status(deep and svc.settings.internal_api_key is not None)


async def _run(svc: Services, job: Job, feature: str, consented: bool) -> AssistedText:
    problem = svc.groq.availability_problem()
    if problem:
        return AssistedText(feature=feature, state="disabled" if not svc.settings.enable_groq else "unavailable", message=problem)
    if not job.completed:
        raise HTTPException(status.HTTP_409_CONFLICT, "The analysis is still running. Try again when it has finished.")
    cached = job.assisted.get(feature)
    if cached and cached.state == "completed":
        return cached
    facts = assist.build_facts(job, feature, svc.settings.groq_max_input_words)
    if facts.empty:
        return AssistedText(feature=feature, state="not_applicable", message="There are no completed results of this kind to explain.")
    if not consented:
        return AssistedText(
            feature=feature, state="consent_required",
            message="Consent is required: analysis results and up to "
            f"{facts.excerpt_words} words of flagged excerpts would be sent to Groq.",
        )
    if job.assist_calls >= MAX_CALLS_PER_JOB:
        return AssistedText(feature=feature, state="failed", message="The AI-assisted explanation limit for this analysis was reached.")
    job.assist_calls += 1
    try:
        c = await svc.groq.chat(assist.SYSTEM_PROMPT, assist.build_user_prompt(feature, facts))
    except ProviderUnavailable as e:
        return AssistedText(feature=feature, state="unavailable", message=str(e))
    except ProviderError as e:
        log.warning("groq call failed: %s", type(e).__name__)
        return AssistedText(feature=feature, state="failed", message=str(e))
    text, warnings = assist.validate_output(c.text, facts)
    if c.finish_reason == "length":
        warnings.append("The explanation was cut off at the length limit.")
    result = AssistedText(
        feature=feature, state="completed", text=text, model=c.model, warnings=warnings,
        excerpt_words_sent=facts.excerpt_words, prompt_tokens=c.prompt_tokens, completion_tokens=c.completion_tokens,
    )
    job.assisted[feature] = result
    return result


@router.post("/groq/explain", response_model=AssistedText, dependencies=[Depends(rate_limited)])
async def explain(request: Request, req: AssistRequest):
    job = await get_job(request, req.job_id)
    return await _run(get_services(request), job, req.feature, req.consent.send_excerpts_to_groq)


@router.post("/groq/summarize", response_model=AssistedText, dependencies=[Depends(rate_limited)])
async def summarize(request: Request, req: SummarizeRequest):
    """Readable summary of the analysis; stored with the job and included in the PDF report."""
    job = await get_job(request, req.job_id)
    return await _run(get_services(request), job, "report_summary", req.consent.send_excerpts_to_groq)
