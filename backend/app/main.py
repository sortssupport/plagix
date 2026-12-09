"""PLAGIX Plagiarism & AI Detector — FastAPI application."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.routers import analysis, documents, groq, health, webhooks
from app.security import NoContentFilter
from app.services import Services

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
for h in logging.getLogger().handlers:
    h.addFilter(NoContentFilter())
log = logging.getLogger("plagix")

MAX_BODY_OVERHEAD = 1024 * 1024


async def _purge_loop(svc: Services):
    while True:
        await asyncio.sleep(60)
        n = await svc.store.purge_expired()
        if n:
            log.info("purged %d expired job(s)", n)


def create_app(settings: Settings | None = None, services: Services | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        svc = services or Services.build(settings)
        app.state.services = svc
        groq_problem = svc.groq.availability_problem()
        log.info("groq: %s", "enabled, model=" + settings.groq_model if not groq_problem else groq_problem)
        purger = asyncio.create_task(_purge_loop(svc))
        yield
        purger.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await purger
        await svc.aclose()

    is_prod = settings.environment == "production"
    app = FastAPI(
        title="PLAGIX Plagiarism & AI Detector API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None if is_prod else "/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-API-Key"],
        max_age=600,
    )

    body_limit = max(settings.max_upload_bytes, settings.max_text_chars * 4 * 6) + MAX_BODY_OVERHEAD

    @app.middleware("http")
    async def limits_and_headers(request: Request, call_next):
        cl = request.headers.get("content-length")
        if cl is not None and (not cl.isdigit() or int(cl) > body_limit):
            return JSONResponse({"detail": "Request body too large."}, status_code=413)
        if (
            cl is None
            and request.method in ("POST", "PUT", "PATCH")
            and "chunked" in request.headers.get("transfer-encoding", "")
            and not request.url.path.startswith("/api/webhooks/")  # webhook routes enforce their own cap
        ):
            return JSONResponse({"detail": "Content-Length is required."}, status_code=411)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers.setdefault("Cache-Control", "no-store")
        if is_prod:
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, exc: RequestValidationError):
        # Never echo submitted input (document text) back in error bodies.
        errors = [{"loc": list(e.get("loc", [])), "msg": e.get("msg", "Invalid value"), "type": e.get("type")} for e in exc.errors()]
        return JSONResponse({"detail": errors}, status_code=422)

    @app.exception_handler(HTTPException)
    async def http_handler(_request: Request, exc: HTTPException):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(Exception)
    async def unhandled(_request: Request, exc: Exception):
        log.error("unhandled error: %s", type(exc).__name__)
        return JSONResponse({"detail": "An internal error occurred."}, status_code=500)

    app.include_router(health.router)
    app.include_router(analysis.router)
    app.include_router(documents.router)
    app.include_router(groq.router)
    app.include_router(webhooks.router)
    return app


app = create_app()
