"""
Deterministic evaluation for the scope review assistant.

Everything in this module is computed without a language model, which is deliberate. The
Module 7 milestone found that the LLM judge's citation-accuracy scores were unusable — the
scale collapsed under one rubric, the judge degenerated into repetition loops on some cases,
and the resulting numbers contradicted a simple mechanical check. The Module 8 evaluation
keeps the judge only for the two dimensions that genuinely need reading comprehension
(groundedness and completeness) and moves everything else here.

Metrics
-------
retrieval_hit(k)      did retrieval surface a document holding the governing rule?
citation_validity     do the [n] markers point at context slots that were supplied?
citation_coverage     what share of policy statements carry a marker at all?
verdict_correct       does the card's verdict match the answer key?
contradiction_flag    does the card claim coverage while quoting an exclusion?
format_adherence      are all required card fields present?
"""

from __future__ import annotations

import re

import pandas as pd

CLAIM_FIELDS = ["Supporting Policy Evidence", "Evidence Direction"]


def _field(answer: str, field: str) -> str:
    pattern = rf"\*\*{re.escape(field)}:?\*\*\s*(.*?)(?=\n\*\*|\Z)"
    match = re.search(pattern, answer, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""


def retrieval_hit(expected_sources: str, retrieved_sources: list[str], k: int) -> bool | None:
    """A hit if any document named in the answer key appears in the top-k retrieved sources.

    Module 6 required one specific document and recorded a miss when retrieval returned a
    different document stating the same rule. Accepting any listed document measures what the
    task actually needs.
    """
    if str(expected_sources).strip().upper() == "NONE":
        return None
    expected = [s.strip() for s in str(expected_sources).split("|")]
    return any(source in retrieved_sources[:k] for source in expected)


def citation_validity(answer: str, n_context_slots: int) -> float | None:
    """Share of [n] markers pointing at a context slot that was actually supplied."""
    markers = sorted({int(m) for m in re.findall(r"\[(\d+)\]", answer)})
    if not markers:
        return None
    valid = [m for m in markers if 1 <= m <= n_context_slots]
    return round(len(valid) / len(markers), 3)


def citation_coverage(answer: str) -> float | None:
    """Share of policy-stating sentences that carry a citation marker.

    This replaces the Module 7 LLM-judged "citation accuracy", which could not distinguish
    "cited the wrong passage" from "did not attach a marker to every claim". Sentences shorter
    than four words are ignored as fragments.
    """
    sentences = []
    for field in CLAIM_FIELDS:
        text = _field(answer, field)
        if not text:
            continue
        for line in re.split(r"(?<=[.;])\s+|\n+", text):
            cleaned = line.strip(" -*•\t")
            if len(cleaned.split()) >= 4:
                sentences.append(cleaned)
    if not sentences:
        return None
    cited = [s for s in sentences if re.search(r"\[\d+\]", s)]
    return round(len(cited) / len(sentences), 3)


def verdict_correct(expected_verdict: str, produced_verdict: str) -> str:
    """String match against the answer key over a controlled vocabulary."""
    if not produced_verdict or produced_verdict == "unparsed":
        return "unparsed"
    return "yes" if str(produced_verdict).strip().lower() == str(expected_verdict).strip().lower() else "no"


def summarize_condition(frame: pd.DataFrame) -> dict:
    """One row of the condition comparison table."""
    scored = frame[frame.verdict_correct.isin(["yes", "no"])]
    return {
        "tests": int(frame.test_id.nunique()),
        "retrieval_hit_at_k": round(frame.retrieval_hit.dropna().mean(), 3)
        if frame.retrieval_hit.notna().any() else None,
        "citation_validity": round(frame.citation_validity.dropna().mean(), 3)
        if frame.citation_validity.notna().any() else None,
        "citation_coverage": round(frame.citation_coverage.dropna().mean(), 3)
        if frame.citation_coverage.notna().any() else None,
        "verdict_correct_rate": round((scored.verdict_correct == "yes").mean(), 3) if len(scored) else None,
        "verdict_cases_scored": len(scored),
        "contradictions": int(frame.contradiction_flag.sum()),
        "format_adherence": round(frame.format_adherence.mean(), 3),
        "groundedness": round(frame.groundedness.dropna().mean(), 3)
        if frame.groundedness.notna().any() else None,
        "completeness": round(frame.completeness.dropna().mean(), 3)
        if frame.completeness.notna().any() else None,
        "mean_response_seconds": round(frame.response_time_seconds.mean(), 2),
        "mean_tokens_per_second": round(frame.tokens_per_second.mean(), 2),
        "mean_completion_tokens": round(frame.completion_tokens.mean(), 1),
    }
