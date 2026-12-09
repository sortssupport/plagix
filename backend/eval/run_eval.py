"""Evaluate the configured AI-detection provider against a labelled JSONL dataset.

Usage (from backend/):
    python -m eval.run_eval data.jsonl [--mixed-as-positive] [--out results.json]

Each JSONL line: {"id": "...", "text": "...", "label": "human"|"ai",
                  "language": "en", "genre": "essay", "source": "where the sample came from"}

This calls the REAL provider (costs credits) and needs GPTZERO_API_KEY. Results are reported
overall and broken down by language, genre and length bucket. Raw texts are never written to output.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from collections import defaultdict
from pathlib import Path

import httpx

from app.config import get_settings
from app.providers.base import ProviderError, ProviderUnavailable
from app.providers.gptzero import GPTZeroClient
from app.text.processing import compute_stats
from eval.metrics import binary_metrics, brier_score, expected_calibration_error


def length_bucket(words: int) -> str:
    return "<150" if words < 150 else "150-499" if words < 500 else "500-1499" if words < 1500 else "1500+"


def summarize(rows: list[dict], mixed_positive: bool) -> dict:
    labels = [1 if r["label"] == "ai" else 0 for r in rows]
    preds = [1 if r["predicted"] == "ai" or (mixed_positive and r["predicted"] == "mixed") else 0 for r in rows]
    probs = [r["p_ai"] if r["p_ai"] is not None else 0.0 for r in rows]
    ece, table = expected_calibration_error(labels, probs)
    return {
        **binary_metrics(labels, preds).as_dict(),
        "brier_p_ai": brier_score(labels, probs),
        "ece_p_ai": ece,
        "reliability": table,
    }


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset", type=Path)
    ap.add_argument("--mixed-as-positive", action="store_true")
    ap.add_argument("--out", type=Path, default=Path("eval_results.json"))
    args = ap.parse_args()

    samples = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    async with httpx.AsyncClient() as http:
        client = GPTZeroClient(get_settings(), http)
        rows, errors = [], 0
        for s in samples:
            if s.get("label") not in ("human", "ai"):
                continue
            try:
                r = await client.predict(s["text"])
            except (ProviderError, ProviderUnavailable) as e:
                errors += 1
                print(f"{s.get('id')}: {e}")
                continue
            probs = r["class_probabilities"] or {}
            rows.append({
                "id": s.get("id"), "label": s["label"], "predicted": r["provider_predicted_class"],
                "p_ai": probs.get("ai"), "p_mixed": probs.get("mixed"), "confidence": r["confidence_category"],
                "language": s.get("language", "unknown"), "genre": s.get("genre", "unknown"),
                "length": length_bucket(compute_stats(s["text"]).words),
            })

    report = {"n_samples": len(samples), "n_scored": len(rows), "errors": errors,
              "mixed_as_positive": args.mixed_as_positive, "overall": summarize(rows, args.mixed_as_positive)}
    for dim in ("language", "genre", "length", "confidence"):
        groups = defaultdict(list)
        for r in rows:
            groups[r[dim]].append(r)
        report[f"by_{dim}"] = {k: summarize(v, args.mixed_as_positive) for k, v in groups.items()}
    report["predictions"] = rows  # ids and outputs only, never texts
    args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["overall"], indent=2))


if __name__ == "__main__":
    asyncio.run(main())
