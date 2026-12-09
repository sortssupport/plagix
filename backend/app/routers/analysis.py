from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, Request, Response, status

from app import orchestrator as orch
from app.deps import get_job, get_services, internal_auth, rate_limited
from app.engines import similarity as sim
from app.models import (
    AnalysisReport,
    AnalyzeRequest,
    Checks,
    DuplicateRequest,
    State,
    TextOnlyRequest,
)
from app.reports.pdf import render_pdf
from app.security import client_ip, verify_turnstile
from app.text.processing import normalize

router = APIRouter(prefix="/api", dependencies=[Depends(internal_auth)])

AI_SYNC_WAIT_SECONDS = 100


async def _start(request: Request, req: AnalyzeRequest):
    svc = get_services(request)
    await verify_turnstile(req.turnstile_token, client_ip(request), svc.http, svc.settings)
    return await orch.start_analysis(svc, req)


@router.post("/analyze", status_code=status.HTTP_202_ACCEPTED, response_model=AnalysisReport,
             dependencies=[Depends(rate_limited)])
async def analyze(request: Request, req: AnalyzeRequest):
    """Start a full analysis. Poll GET /api/reports/{job_id} until `completed` is true."""
    job = await _start(request, req)
    return orch.build_report(job)


# ---------------------------------------------------------------- plagiarism


def _only(checks: str) -> Checks:
    return Checks(plagiarism=checks == "plagiarism", ai_detection=checks == "ai", duplicate=False, grammar=False, citations=False)


@router.post("/plagiarism/submit", status_code=status.HTTP_202_ACCEPTED, dependencies=[Depends(rate_limited)])
async def plagiarism_submit(request: Request, req: TextOnlyRequest):
    job = await _start(request, AnalyzeRequest(text=req.text, consent=req.consent, turnstile_token=req.turnstile_token, checks=_only("plagiarism")))
    await asyncio.sleep(0.05)
    return {"job_id": job.id, "status": job.plagiarism.status}


@router.post("/plagiarism/check", status_code=status.HTTP_202_ACCEPTED, dependencies=[Depends(rate_limited)])
async def plagiarism_check(request: Request, req: TextOnlyRequest):
    """Alias of submit: internet plagiarism scans are asynchronous by nature."""
    return await plagiarism_submit(request, req)


@router.get("/plagiarism/status/{job_id}")
async def plagiarism_status(request: Request, job_id: str):
    job = await get_job(request, job_id)
    if job.plagiarism is None:
        return {"job_id": job.id, "status": None}
    return {"job_id": job.id, "status": job.plagiarism.status, "passages_pending": len(job.copyleaks_pending_exports)}


@router.get("/plagiarism/report/{job_id}")
async def plagiarism_report(request: Request, job_id: str):
    job = await get_job(request, job_id)
    return {"job_id": job.id, "plagiarism": job.plagiarism}


# ---------------------------------------------------------------- AI detection


@router.post("/ai-detection/check", dependencies=[Depends(rate_limited)])
async def ai_check(request: Request, req: TextOnlyRequest):
    """Runs AI detection and waits for the provider (up to ~100 s)."""
    job = await _start(request, AnalyzeRequest(text=req.text, consent=req.consent, turnstile_token=req.turnstile_token, checks=_only("ai")))
    for _ in range(AI_SYNC_WAIT_SECONDS * 10):
        if job.ai_detection.status.state != State.PENDING:
            break
        await asyncio.sleep(0.1)
    return {"job_id": job.id, "ai_detection": job.ai_detection}


@router.get("/ai-detection/status/{job_id}")
async def ai_status(request: Request, job_id: str):
    job = await get_job(request, job_id)
    return {"job_id": job.id, "ai_detection": job.ai_detection}


# ---------------------------------------------------------------- local / supporting


@router.post("/duplicate/check", dependencies=[Depends(rate_limited)])
async def duplicate_check(request: Request, req: DuplicateRequest):
    svc = get_services(request)
    text = orch.prepare_text(req.text, svc.settings)
    refs = [(f"ref{i + 1}", r.title, normalize(r.text)) for i, r in enumerate(req.references)]
    dup = await asyncio.to_thread(sim.internal_duplication, text)
    local = await asyncio.to_thread(sim.compare_with_references, text, refs) if refs else None
    return {
        "text": text,
        "duplication": {
            "duplication_percent": dup.duplication_percent,
            "duplicated_words": dup.duplicated_words,
            "pairs": [
                {"first_start": p.first.start, "first_end": p.first.end, "second_start": p.second.start,
                 "second_end": p.second.end, "cosine": p.cosine}
                for p in dup.pairs
            ],
        },
        "local_similarity": None if local is None else {
            "similarity_percent": local.similarity_percent,
            "matched_words": local.matched_words,
            "total_words": local.total_words,
            "references": [
                {**{k: v for k, v in r.__dict__.items() if k != "passages"}, "passages": [p.__dict__ for p in r.passages]}
                for r in local.references
            ],
        },
    }


async def _sync_module(request: Request, req: TextOnlyRequest, module: str):
    svc = get_services(request)
    await verify_turnstile(req.turnstile_token, client_ip(request), svc.http, svc.settings)
    text = orch.prepare_text(req.text, svc.settings)
    job = await svc.store.create(text, orch.document_info("Pasted text", text))
    consent = req.consent.external_providers
    try:
        if module == "grammar":
            await orch.run_grammar(svc, job, consent, req.language)
            return {"text": text, "grammar": job.grammar}
        await orch.run_citations(svc, job, consent)
        return {"text": text, "citations": job.citations}
    finally:
        await svc.store.delete(job.id)  # synchronous checks keep nothing


@router.post("/grammar/check", dependencies=[Depends(rate_limited)])
async def grammar_check(request: Request, req: TextOnlyRequest):
    return await _sync_module(request, req, "grammar")


@router.post("/citations/check", dependencies=[Depends(rate_limited)])
async def citations_check(request: Request, req: TextOnlyRequest):
    return await _sync_module(request, req, "citations")


# ---------------------------------------------------------------- reports


@router.get("/reports/{job_id}", response_model=AnalysisReport)
async def report(request: Request, job_id: str):
    return orch.build_report(await get_job(request, job_id))


@router.get("/reports/{job_id}/pdf")
async def report_pdf(request: Request, job_id: str):
    job = await get_job(request, job_id)
    pdf = await asyncio.to_thread(render_pdf, orch.build_report(job))
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="plagix-report-{job.id[:8]}.pdf"', "Cache-Control": "no-store"},
    )


@router.delete("/reports/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(request: Request, job_id: str):
    """Lets users erase their analysis (and its text) before the TTL expires."""
    job = await get_job(request, job_id)
    await get_services(request).store.delete(job.id)
