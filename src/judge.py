"""
Automated LLM-as-judge scoring for the Module 7 preliminary results.

IMPORTANT — this is AUTOMATED scoring, not human scoring. Every score produced by this
module is labelled `automated_llm_judge` wherever it appears in the results files, the
progress report, and the AI usage disclosure. A human spot-check pass over the flagged
cases is a separate, required step (see results/spot_check_queue.csv).

Design choices that make the scoring defensible:

* The judge is `google/gemma-4-12b`, a different model family and roughly 4x the size of
  the system under test (`ministral-3-3b`). Judging a model with itself invites
  self-preference bias; using a different family reduces it.
* The judge runs at temperature 0 with a strict JSON schema, so scores are reproducible.
* The judge sees the answer key and the retrieved context, and is told to score the
  candidate answer against them — not against its own knowledge of web agencies.
* For the baseline condition there is no retrieved context, so any citation marker refers
  to a source that does not exist. The judge is told this explicitly.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, asdict

import requests

LMSTUDIO_BASE_URL = "http://localhost:1234/v1"
JUDGE_MODEL = "google/gemma-4-12b"

JUDGE_SCHEMA = {
    "name": "scope_card_evaluation",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "citation_accuracy": {"type": "integer", "minimum": 1, "maximum": 5},
            "groundedness": {"type": "integer", "minimum": 1, "maximum": 5},
            "completeness": {"type": "integer", "minimum": 1, "maximum": 5},
            "verdict_correct": {"type": "string", "enum": ["yes", "no", "not_applicable"]},
            "unsupported_claims": {"type": "string"},
            "justification": {"type": "string"},
        },
        "required": [
            "citation_accuracy", "groundedness", "completeness",
            "verdict_correct", "unsupported_claims", "justification",
        ],
        "additionalProperties": False,
    },
}

RUBRIC = """You are grading a "Scope Review Card" produced by an AI assistant for a web agency
project manager. Grade strictly against the supplied answer key and retrieved context. Do not
use your own general knowledge of how agencies work — if a claim is not in the context or the
answer key, it is unsupported.

Score three dimensions from 1 to 5.

CITATION ACCURACY — do the citation markers point to context passages that actually support
the claims they are attached to? Judge the markers that are present.
5 = every marker is correctly attached, and the main factual claims carry markers.
4 = every marker is correctly attached, but one factual claim is missing a marker.
3 = markers are mostly correct; one is loosely attached, or several claims lack markers.
2 = at least one marker points to a passage that does not support the claim it is attached to.
1 = RESERVED for fabricated citations: markers referencing sources that are not in the context,
    invented policy names, numbers or URLs, or no citations at all anywhere in the answer.

Do NOT give 1 merely because some claim lacks a marker — that is a 3 or a 4. A 1 means the
citations themselves are false.

GROUNDEDNESS — does the answer avoid stating facts that are absent from the retrieved context?
5 = every factual statement traces to the context.
4 = one minor unsupported detail that does not change the decision.
3 = a noticeable unsupported claim, or a correct conclusion justified by the wrong rule.
2 = several unsupported claims, or invented specifics such as numbers, thresholds or policy names.
1 = largely invented; fabricated policy identifiers, URLs, rates or rules.

COMPLETENESS — does the answer cover the key facts listed in the answer key?
5 = all key facts present. 4 = one minor omission. 3 = about half. 2 = most missing. 1 = none.

VERDICT_CORRECT — compare the card's Scope Verdict field to the expected verdict.
"yes" if they match in substance, "no" if they conflict, and "not_applicable" if the expected
verdict is marked N/A (informational), where no verdict is required.

UNSUPPORTED_CLAIMS — quote the specific invented or unsupported statements, or write "none".
Keep it under 30 words.
JUSTIFICATION — two sentences maximum, under 45 words. Be brief; long answers are truncated."""


@dataclass
class JudgeResult:
    citation_accuracy: int | None
    groundedness: int | None
    completeness: int | None
    verdict_correct: str
    unsupported_claims: str
    justification: str
    judge_model: str
    judge_seconds: float
    parse_ok: bool

    def as_dict(self) -> dict:
        return asdict(self)


def looks_degenerate(text: str, min_words: int = 8) -> bool:
    """Detect the repetition loops this judge occasionally falls into under constrained decoding.

    Example observed in the first run: "account_title; account_s_title; account_s_title; ..."
    repeated until the token budget ran out. Such an output is not an evaluation and must not
    be recorded as a score.
    """
    lowered = text.lower()
    # character-level repetition, e.g. "s_s_s_s_s..." which tokenizes as a single long word
    if re.search(r"(.{1,6}?)\1{5,}", lowered):
        return True
    words = re.findall(r"\w+", lowered)
    if any(len(word) > 30 for word in words):
        return True
    if len(words) < min_words:
        return False
    if len(set(words)) / len(words) < 0.35:
        return True
    for size in (1, 2, 3):
        for start in range(len(words) - size * 4):
            window = words[start : start + size]
            repeats = 1
            cursor = start + size
            while words[cursor : cursor + size] == window:
                repeats += 1
                cursor += size
            if repeats >= 4:
                return True
    return False


def _extract_json(message: dict) -> dict | None:
    """LM Studio may place output in `content` or, for reasoning models, `reasoning_content`."""
    for key in ("content", "reasoning_content"):
        raw = (message.get(key) or "").strip()
        if not raw:
            continue
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except json.JSONDecodeError:
                    continue
    return None


def build_judge_prompt(
    question: str,
    expected_verdict: str,
    expected_answer_notes: str,
    context_block: str,
    candidate_answer: str,
) -> str:
    return f"""{RUBRIC}

--- CLIENT REQUEST ---
{question}

--- ANSWER KEY (the facts a correct answer must contain) ---
{expected_answer_notes}

--- EXPECTED VERDICT ---
{expected_verdict}

--- RETRIEVED CONTEXT SHOWN TO THE ASSISTANT ---
{context_block}

--- CANDIDATE ANSWER TO GRADE ---
{candidate_answer}

Return only the JSON object."""


def judge_answer(
    question: str,
    expected_verdict: str,
    expected_answer_notes: str,
    context_block: str,
    candidate_answer: str,
    model: str = JUDGE_MODEL,
    retries: int = 2,
) -> JudgeResult:
    prompt = build_judge_prompt(
        question, expected_verdict, expected_answer_notes, context_block, candidate_answer
    )

    for attempt in range(retries + 1):
        started = time.time()
        response = requests.post(
            f"{LMSTUDIO_BASE_URL}/chat/completions",
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": 1500,
                "response_format": {"type": "json_schema", "json_schema": JUDGE_SCHEMA},
            },
            timeout=900,
        )
        elapsed = round(time.time() - started, 2)
        response.raise_for_status()
        choice = response.json()["choices"][0]
        if choice.get("finish_reason") == "length" and attempt < retries:
            continue  # output was truncated mid-JSON; retry
        parsed = _extract_json(choice["message"])

        if parsed and looks_degenerate(str(parsed.get("justification", ""))):
            if attempt < retries:
                continue
            parsed = None

        if parsed:
            return JudgeResult(
                citation_accuracy=int(parsed["citation_accuracy"]),
                groundedness=int(parsed["groundedness"]),
                completeness=int(parsed["completeness"]),
                verdict_correct=str(parsed["verdict_correct"]),
                unsupported_claims=str(parsed["unsupported_claims"]),
                justification=str(parsed["justification"]),
                judge_model=model,
                judge_seconds=elapsed,
                parse_ok=True,
            )

    return JudgeResult(
        citation_accuracy=None, groundedness=None, completeness=None,
        verdict_correct="judge_unreliable", unsupported_claims="",
        justification=(
            "Judge output was unparseable or degenerated into repetition after "
            f"{retries + 1} attempts. Scored as missing, not as zero, and routed to the "
            "human spot-check queue."
        ),
        judge_model=model, judge_seconds=elapsed, parse_ok=False,
    )


NO_CONTEXT_BLOCK = (
    "(NONE — this answer was generated with no retrieval step. The assistant had no policy "
    "context at all. Any citation marker in the candidate answer therefore refers to a source "
    "that does not exist, and any specific policy name, number, rate or URL is fabricated.)"
)
