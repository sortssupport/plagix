"""Copyleaks webhook receivers. Authenticated by per-scan secrets, not by the internal API key."""

from __future__ import annotations

import json
import re

from fastapi import APIRouter, HTTPException, Request, Response, status

from app import orchestrator as orch
from app.deps import get_services
from app.providers.copyleaks import WEBHOOK_TOKEN_HEADER

router = APIRouter(prefix="/api/webhooks/copyleaks")

_ID = re.compile(r"^[a-z0-9]{3,36}$")
_RESULT_ID = re.compile(r"^[A-Za-z0-9_\-.]{1,128}$")
MAX_WEBHOOK_BYTES = 20 * 1024 * 1024


async def _json(request: Request) -> dict:
    body = await request.body()
    if len(body) > MAX_WEBHOOK_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Payload too large.")
    try:
        data = json.loads(body or b"{}")
    except ValueError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid JSON.") from None
    if not isinstance(data, dict):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid payload.")
    return data


def _check_id(value: str, pattern=_ID) -> None:
    if not pattern.match(value):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown scan.")


@router.post("/export/{scan_id}/result/{result_id}", status_code=204)
async def export_result(request: Request, scan_id: str, result_id: str):
    _check_id(scan_id)
    _check_id(result_id, _RESULT_ID)
    await orch.handle_copyleaks_export_result(
        get_services(request), scan_id, result_id, request.headers.get(WEBHOOK_TOKEN_HEADER), await _json(request)
    )
    return Response(status_code=204)


@router.post("/export/{scan_id}/completed", status_code=204)
async def export_completed(request: Request, scan_id: str):
    _check_id(scan_id)
    await _json(request)
    await orch.handle_copyleaks_export_completed(get_services(request), scan_id, request.headers.get(WEBHOOK_TOKEN_HEADER))
    return Response(status_code=204)


@router.post("/{status_name}/{scan_id}", status_code=204)
async def status_webhook(request: Request, status_name: str, scan_id: str):
    _check_id(scan_id)
    if status_name not in {"completed", "error", "creditschecked", "indexed"}:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown status.")
    await orch.handle_copyleaks_status(
        get_services(request), status_name, scan_id, request.headers.get(WEBHOOK_TOKEN_HEADER), await _json(request)
    )
    return Response(status_code=204)
