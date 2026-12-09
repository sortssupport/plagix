"""Metrics for evaluating an AI-writing detector against labelled data.

Labels are binary: 1 = AI-generated, 0 = human-written ("mixed" samples should be
evaluated separately, see README in this folder). A prediction is "positive" when the
provider's predicted class is "ai" (optionally "mixed", configurable by the caller).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class BinaryMetrics:
    n: int
    tp: int
    fp: int
    tn: int
    fn: int
    precision: float | None
    recall: float | None
    f1: float | None
    false_positive_rate: float | None
    false_negative_rate: float | None
    accuracy: float | None

    def as_dict(self):
        return asdict(self)


def _div(a: float, b: float) -> float | None:
    return round(a / b, 4) if b else None


def binary_metrics(labels: list[int], preds: list[int]) -> BinaryMetrics:
    if len(labels) != len(preds):
        raise ValueError("labels and predictions must have equal length")
    tp = sum(1 for y, p in zip(labels, preds) if y == 1 and p == 1)
    fp = sum(1 for y, p in zip(labels, preds) if y == 0 and p == 1)
    tn = sum(1 for y, p in zip(labels, preds) if y == 0 and p == 0)
    fn = sum(1 for y, p in zip(labels, preds) if y == 1 and p == 0)
    precision = _div(tp, tp + fp)
    recall = _div(tp, tp + fn)
    f1 = _div(2 * precision * recall, precision + recall) if precision is not None and recall is not None else None
    return BinaryMetrics(
        n=len(labels), tp=tp, fp=fp, tn=tn, fn=fn,
        precision=precision, recall=recall, f1=f1,
        false_positive_rate=_div(fp, fp + tn),
        false_negative_rate=_div(fn, fn + tp),
        accuracy=_div(tp + tn, len(labels)),
    )


def brier_score(labels: list[int], probs: list[float]) -> float | None:
    if not labels:
        return None
    return round(sum((p - y) ** 2 for y, p in zip(labels, probs)) / len(labels), 4)


def expected_calibration_error(labels: list[int], probs: list[float], bins: int = 10) -> tuple[float | None, list[dict]]:
    """ECE with equal-width bins; also returns the reliability table."""
    if not labels:
        return None, []
    table, ece = [], 0.0
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, p in enumerate(probs) if (lo <= p < hi) or (b == bins - 1 and p == 1.0)]
        if not idx:
            continue
        conf = sum(probs[i] for i in idx) / len(idx)
        acc = sum(labels[i] for i in idx) / len(idx)
        ece += len(idx) / len(labels) * abs(acc - conf)
        table.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": len(idx), "mean_prob": round(conf, 4), "observed_ai_rate": round(acc, 4)})
    return round(ece, 4), table
