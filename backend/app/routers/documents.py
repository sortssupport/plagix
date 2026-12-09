from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status

from app.deps import get_services, internal_auth, rate_limited
from app.documents import DocumentError, extract_document
from app.text.processing import compute_stats

router = APIRouter(prefix="/api/documents", dependencies=[Depends(internal_auth), Depends(rate_limited)])


async def _extract(request: Request, file: UploadFile):
    svc = get_services(request)
    limit = svc.settings.max_upload_bytes
    try:
        data = await file.read(limit + 1)  # bounded read
    finally:
        await file.close()  # releases any spooled temporary file immediately
    name = (file.filename or "document")[-255:]
    try:
        doc = await asyncio.to_thread(extract_document, name, data, limit)
    except DocumentError as e:
        code = status.HTTP_413_CONTENT_TOO_LARGE if e.code == "file_too_large" else status.HTTP_422_UNPROCESSABLE_CONTENT
        raise HTTPException(code, {"code": e.code, "message": e.message}) from None
    finally:
        del data
    if len(doc.text) > svc.settings.max_text_chars:
        doc.warnings.append(
            f"Extracted text was truncated to the {svc.settings.max_text_chars:,}-character analysis limit."
        )
        doc.text = doc.text[: svc.settings.max_text_chars]
    s = compute_stats(doc.text)
    return {
        "filename": doc.filename,
        "detected_type": doc.detected_type,
        "pages": doc.pages,
        "needs_ocr": doc.needs_ocr,
        "ocr_available": False,
        "warnings": doc.warnings,
        "text": doc.text,
        "stats": {"words": s.words, "characters": s.characters, "sentences": s.sentences, "paragraphs": s.paragraphs},
    }


@router.post("/extract")
async def extract(request: Request, file: UploadFile = File(...)):
    """Extract text from PDF, DOCX or TXT. The file is processed in memory and never stored."""
    return await _extract(request, file)


@router.post("/upload")
async def upload(request: Request, file: UploadFile = File(...)):
    """Same as /extract (uploads are not persisted)."""
    return await _extract(request, file)
