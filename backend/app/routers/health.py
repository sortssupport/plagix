from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.deps import get_services, internal_auth
from app.providers.base import usage

router = APIRouter(prefix="/api")


@router.get("/health")
async def health(request: Request):
    svc = get_services(request)
    return {"status": "ok", "environment": svc.settings.environment, "active_jobs": len(svc.store)}


@router.get("/health/providers", dependencies=[Depends(internal_auth)])
async def provider_health(request: Request, deep: bool = False):
    """Which providers are configured. `deep=true` performs authenticated test calls (internal key required)."""
    svc = get_services(request)
    deep = deep and svc.settings.internal_api_key is not None
    name, detector = svc.ai_detector
    return {
        "plagiarism": {"provider": "copyleaks", **(await svc.copyleaks.health(deep))},
        "web_search": {"provider": "tavily", **(await svc.tavily.health(deep))},
        "academic_search": {"provider": "openalex", **(await svc.openalex.health(deep))},
        "ai_detection": {"provider": name, **(await detector.health(deep))},
        "grammar": {"provider": "languagetool", **(await svc.languagetool.health(deep))},
        "llm_assist": await svc.groq.status(deep),
        "citations": {"provider": "crossref", "configured": True, "ok": None, "detail": "Public API; no key required."},
        "ocr": {"provider": "google-cloud-vision", "configured": False, "ok": False, "detail": "Not implemented yet."},
        "turnstile": {"configured": svc.settings.turnstile_secret_key is not None},
    }


@router.get("/admin/usage", dependencies=[Depends(internal_auth)])
async def usage_stats(request: Request):
    if get_services(request).settings.internal_api_key is None:
        return {"detail": "Set INTERNAL_API_KEY to enable usage reporting."}
    return usage.snapshot()
