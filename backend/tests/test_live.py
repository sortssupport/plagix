"""Opt-in live smoke tests against real providers: RUN_LIVE_TESTS=1 pytest tests/test_live.py

Uses backend/.env. Each test makes one small real request (Groq free tier: one short completion).
"""

import os

import httpx
import pytest

from app.config import Settings
from app.providers.groq import GroqClient

pytestmark = pytest.mark.skipif(os.environ.get("RUN_LIVE_TESTS") != "1", reason="set RUN_LIVE_TESTS=1 to run live tests")


async def test_groq_live_model_and_completion():
    s = Settings()  # reads backend/.env
    if not (s.groq_api_key and s.groq_model):
        pytest.skip("GROQ_API_KEY / GROQ_MODEL not configured")
    s.enable_groq = True
    async with httpx.AsyncClient() as http:
        g = GroqClient(s, http)
        assert await g.model_available(), f"{s.groq_model} not in Groq's active model list"
        c = await g.chat("Reply with exactly: OK", "Health check.", max_tokens=200)
        print(f"\nlive groq: model={c.model} finish={c.finish_reason} prompt_tokens={c.prompt_tokens} "
              f"completion_tokens={c.completion_tokens} rate={g.last_rate_limit}")
        assert c.text


LIVE_TEXT = (
    "When in the Course of human events, it becomes necessary for one people to dissolve the political bands which "
    "have connected them with another, and to assume among the powers of the earth, the separate and equal station to "
    "which the Laws of Nature and of Nature's God entitle them, a decent respect to the opinions of mankind requires "
    "that they should declare the causes which impel them to the separation.\n\n"
    "My grandmother kept a small notebook of recipes that nobody else in the family was ever allowed to read.\n\n"
    "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks that "
    "include an encoder and a decoder. The best performing models also connect the encoder and decoder through an "
    "attention mechanism. We propose a new simple network architecture, the Transformer, based solely on attention "
    "mechanisms, dispensing with recurrence and convolutions entirely."
)


async def test_source_search_live_finds_real_sources():
    """Real Tavily + OpenAlex search: at most 3 Tavily credits and 2 OpenAlex searches."""
    from app.engines import sources as srcs
    from app.providers.openalex import OpenAlexClient
    from app.providers.tavily import TavilyClient

    s = Settings()
    if not (s.tavily_api_key and s.enable_tavily_search):
        pytest.skip("Tavily not configured")
    s.tavily_max_queries_per_check = 3
    s.openalex_max_queries_per_check = 2
    async with httpx.AsyncClient(timeout=30) as http:
        tav, oa = TavilyClient(s, http), OpenAlexClient(s, http)
        print(f"\ntavily plan usage before: {await tav.plan_usage()}")
        outcome, cands = await srcs.discover(LIVE_TEXT, tav, oa, s)
        outcome = srcs.compare(LIVE_TEXT, outcome, cands)
        print(f"queries={len(outcome.queries)} web={outcome.web_queries_run}({outcome.web_state}) "
              f"academic={outcome.academic_queries_run}({outcome.academic_state}) compared={outcome.candidates_compared} "
              f"matched_words={outcome.matched_words}/{outcome.total_words} msgs={outcome.messages}")
        for m in outcome.sources[:8]:
            print(f"  {m.candidate.category:8} {m.matched_words:4}w {m.similarity_percent:5.1f}%  {m.candidate.url}")
        assert outcome.web_queries_run > 0
        assert outcome.sources, "expected at least one real matching source for well-known public texts"
        for m in outcome.sources:
            assert m.candidate.url and m.candidate.url.startswith("http")
            for x in m.matches:  # every reported passage really occurs in the source text
                assert x.source_excerpt and x.source_excerpt in m.candidate.content
