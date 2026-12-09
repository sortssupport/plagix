"""Test harness. Mocked provider transports exist ONLY here, never in application code."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable

import httpx
import pytest

from app.config import Settings
from app.main import create_app
from app.services import Services

ESSAY = (
    "Photosynthesis is the process by which green plants convert light energy into chemical energy. "
    "During this process, carbon dioxide and water are transformed into glucose and oxygen. "
    "The light-dependent reactions take place in the thylakoid membranes of the chloroplast. "
    "The Calvin cycle then uses the energy stored in ATP and NADPH to fix carbon into sugars. "
    "Understanding these steps helps explain why plants are essential for life on Earth."
)


class MockProviders:
    """Routes outbound provider HTTP calls to per-test handlers; records requests."""

    def __init__(self):
        self.routes: dict[tuple[str, str], Callable[[httpx.Request], httpx.Response]] = {}
        self.calls: list[httpx.Request] = []

    def on(self, method: str, prefix: str, handler):
        self.routes[(method, prefix)] = handler

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        url = str(request.url)
        for (method, prefix), fn in self.routes.items():
            if request.method == method and url.startswith(prefix):
                return fn(request)
        return httpx.Response(599, json={"error": f"unmocked {request.method} {url}"})

    def called(self, prefix: str) -> list[httpx.Request]:
        return [r for r in self.calls if str(r.url).startswith(prefix)]


def make_settings(**overrides) -> Settings:
    base = dict(
        _env_file=None,
        environment="test",
        rate_limit_per_minute=1000,
        min_text_words=20,
    )
    # Tests that supply paid-provider keys mean "enabled"; production requires the explicit flag.
    if overrides.get("copyleaks_api_key"):
        base["enable_copyleaks"] = True
    if overrides.get("gptzero_api_key"):
        base["enable_gptzero"] = True
    base.update(overrides)
    return Settings(**base)


@pytest.fixture
def mock_providers():
    return MockProviders()


@pytest.fixture
def build_client(mock_providers):
    clients = []

    async def _build(**overrides):
        settings = make_settings(**overrides)
        http = httpx.AsyncClient(transport=httpx.MockTransport(mock_providers.handler))
        svc = Services.build(settings, http=http)
        app = create_app(settings, svc)
        app.state.services = svc
        client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        clients.append((client, svc))
        return client, svc

    yield _build
    for client, svc in clients:
        asyncio.get_event_loop  # noqa: B018 (keep loop reference)
        for t in list(svc.tasks):
            t.cancel()


async def wait_for(predicate, timeout: float = 3.0):
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while loop.time() < end:
        if predicate():
            return
        await asyncio.sleep(0.02)
    raise AssertionError("condition not met in time")


def j(obj) -> bytes:
    return json.dumps(obj).encode()
