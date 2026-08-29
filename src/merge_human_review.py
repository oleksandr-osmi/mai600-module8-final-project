"""
Fold the human spot-check scores into the results, and replace the judge's verdict opinion
with a deterministic check.

Two things this script establishes, both of which reduce dependence on the LLM judge:

1. VERDICT CORRECTNESS IS DETERMINISTIC. `extract_verdict()` normalizes every card's Scope
   Verdict to a controlled vocabulary, so comparing it to the answer key is a string match,
   not a judgement. This is more reliable than asking the judge, and it recovers cases the
   judge could not score at all (T13).

2. HUMAN-VERSUS-JUDGE AGREEMENT IS ARITHMETIC. Comparing the reviewer's 1-5 scores to the
   judge's needs no model either. Agreement is computed per dimension and per case.

Usage:  python3 src/merge_human_review.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

RESULTS_DIR = PROJECT_ROOT / "results"

DIMENSIONS = [
    ("citation_accuracy", "judge_citation_accuracy", "human_citation_accuracy_1_5"),
    ("groundedness", "judge_groundedness", "human_groundedness_1_5"),
    ("completeness", "judge_completeness", "human_completeness_1_5"),
]


def deterministic_verdict(expected: str, produced: str) -> str:
    """Compare the produced Scope Verdict to the answer key. No model involved."""
    if str(expected).startswith("N/A"):
        return "not_applicable"
    return "yes" if str(produced).strip().lower() == str(expected).strip().lower() else "no"


def main() -> None:
    evaluation = pd.read_csv(RESULTS_DIR / "evaluation_scores.csv")
    spot = pd.read_csv(RESULTS_DIR / "spot_check_queue.csv")

    # idempotent: drop anything a previous run of this script added
    evaluation = evaluation.drop(
        columns=[c for c in evaluation.columns
                 if c.startswith("human_") or c == "verdict_correct_deterministic"],
        errors="ignore",
    )

    # ---- 1. deterministic verdict correctness, both conditions ----
    evaluation["verdict_correct_deterministic"] = [
        deterministic_verdict(row.expected_verdict, row.verdict_produced)
        for row in evaluation.itertuples()
    ]
    judged = evaluation[evaluation.verdict_correct.isin(["yes", "no"])]
    mismatch = judged[judged.verdict_correct != judged.verdict_correct_deterministic]
    print(f"judge vs deterministic verdict: {len(mismatch)} disagreement(s) "
          f"across {len(judged)} judged rows")

    # ---- 2. merge the human spot-check scores ----
    human_columns = ["human_citation_accuracy_1_5", "human_groundedness_1_5",
                     "human_completeness_1_5", "human_notes"]
    human = spot[["test_id", *human_columns]].copy()
    human["human_reviewed"] = human[human_columns[:3]].notna().any(axis=1)

    evaluation = evaluation.merge(human, on="test_id", how="left")
    # the spot-check reviews the RAG condition only
    for column in [*human_columns, "human_reviewed"]:
        evaluation.loc[evaluation.system_version != "slm_plus_rag", column] = None
    evaluation["human_reviewed"] = evaluation["human_reviewed"].fillna(False).astype(bool)

    # ---- 3. agreement, computed rather than asked for ----
    agreement_rows = []
    for row in spot.itertuples():
        per_dimension, deltas = {}, []
        for name, judge_column, human_column in DIMENSIONS:
            judge_score = getattr(row, judge_column)
            human_score = getattr(row, human_column)
            if pd.isna(judge_score) or pd.isna(human_score):
                per_dimension[name] = "unscored"
                continue
            delta = human_score - judge_score
            deltas.append(delta)
            per_dimension[name] = "exact" if delta == 0 else f"{delta:+g}"

        if not deltas:
            summary = "not_comparable"
        elif all(d == 0 for d in deltas):
            summary = "yes"
        elif all(abs(d) <= 1 for d in deltas):
            summary = "within_1"
        else:
            summary = "no"

        agreement_rows.append({
            "test_id": row.test_id,
            "agreement": summary,
            "max_abs_delta": max((abs(d) for d in deltas), default=None),
            **{f"delta_{name}": value for name, value in per_dimension.items()},
        })

    agreement = pd.DataFrame(agreement_rows)
    spot = spot.drop(columns=["human_agrees_with_judge_yes_no"], errors="ignore").merge(
        agreement[["test_id", "agreement", "max_abs_delta"]], on="test_id", how="left"
    )
    spot["human_verdict_correct_yes_no"] = [
        evaluation.loc[
            (evaluation.test_id == tid) & (evaluation.system_version == "slm_plus_rag"),
            "verdict_correct_deterministic",
        ].iloc[0]
        for tid in spot.test_id
    ]

    evaluation.to_csv(RESULTS_DIR / "evaluation_scores.csv", index=False)
    spot.to_csv(RESULTS_DIR / "spot_check_queue.csv", index=False)
    agreement.to_csv(RESULTS_DIR / "human_judge_agreement.csv", index=False)

    # ---- 4. report ----
    comparable = agreement[agreement.agreement != "not_comparable"]
    exact_cells = sum(
        1 for row in spot.itertuples()
        for _, jc, hc in DIMENSIONS
        if not pd.isna(getattr(row, jc)) and not pd.isna(getattr(row, hc))
        and getattr(row, hc) == getattr(row, jc)
    )
    scored_cells = sum(
        1 for row in spot.itertuples()
        for _, jc, hc in DIMENSIONS
        if not pd.isna(getattr(row, jc)) and not pd.isna(getattr(row, hc))
    )
    print(f"\nhuman spot-check: {int(comparable.shape[0])} of {len(spot)} queued cases comparable")
    print(f"cell-level exact agreement: {exact_cells}/{scored_cells} "
          f"({exact_cells / scored_cells:.0%})")
    print(f"cases with no dimension differing by more than 1: "
          f"{(comparable.max_abs_delta <= 1).sum()}/{len(comparable)}")
    print(f"unscored by both judge and human: "
          f"{', '.join(agreement[agreement.agreement == 'not_comparable'].test_id) or 'none'}")

    rag = evaluation[evaluation.system_version == "slm_plus_rag"]
    base = evaluation[evaluation.system_version == "baseline_no_rag"]
    for label, frame in (("SLM + RAG", rag), ("baseline", base)):
        scored = frame[frame.verdict_correct_deterministic.isin(["yes", "no"])]
        correct = (scored.verdict_correct_deterministic == "yes").sum()
        print(f"verdict correctness (deterministic), {label:10s}: "
              f"{correct}/{len(scored)} ({correct / len(scored):.1%})")

    # refresh the condition summary with the deterministic verdict metric
    summary = pd.read_csv(RESULTS_DIR / "condition_summary.csv")
    rates = {}
    for condition, frame in evaluation.groupby("system_version"):
        scored = frame[frame.verdict_correct_deterministic.isin(["yes", "no"])]
        rates[condition] = round((scored.verdict_correct_deterministic == "yes").mean(), 3)
    summary["verdict_correct_rate_deterministic"] = summary.system_version.map(rates)
    summary["verdict_cases_scored"] = summary.system_version.map(
        lambda c: int(evaluation[(evaluation.system_version == c)
                                 & evaluation.verdict_correct_deterministic.isin(["yes", "no"])].shape[0])
    )
    summary.to_csv(RESULTS_DIR / "condition_summary.csv", index=False)

    print("\nwrote evaluation_scores.csv, spot_check_queue.csv, human_judge_agreement.csv, condition_summary.csv")


if __name__ == "__main__":
    main()
