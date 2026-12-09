from __future__ import annotations

from fastapi import HTTPException, Request, status

from app.jobs import Job
from app.security import client_ip, require_internal_key
from app.services import Services


def get_services(request: Request) -> Services:
    return request.app.state.services


def internal_auth(request: Request) -> None:
    require_internal_key(request, get_services(request).settings)


def rate_limited(request: Request) -> None:
    svc = get_services(request)
    ok, retry = svc.limiter.check(client_ip(request))
    if not ok:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many requests. Please wait and try again.",
            headers={"Retry-After": str(retry)},
        )


async def get_job(request: Request, job_id: str) -> Job:
    if not (len(job_id) == 32 and all(c in "0123456789abcdef" for c in job_id)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found or expired.")
    job = await get_services(request).store.get(job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found or expired.")
    return job
