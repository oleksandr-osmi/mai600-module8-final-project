"""
Build the improvement evidence the capstone rubric asks for, plus the two result charts.

The primary comparison is `module7_rag` against `module8_rag` **within the same run** — same
24 test cases, same corpus, same metric definitions, same model. That isolates the effect of
the Module 8 changes. The numbers in the Module 7 submission itself came from a 17-case set
with different metric definitions, so they are reported as historical context, not as a
like-for-like delta.

Outputs
-------
results/improvement_comparison.csv   the before/after table
results/benchmark_results.csv        latency and throughput per condition
images/evaluation_chart.png          baseline vs prototype vs final
images/improvement_chart.png         prototype vs final, metric by metric
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
RESULTS, IMAGES = ROOT / "results", ROOT / "images"
IMAGES.mkdir(exist_ok=True)

BASE, PROTO, FINAL = "baseline_no_rag", "module7_rag", "module8_rag"
LABELS = {BASE: "Baseline\n(no retrieval)", PROTO: "Module 7\nprototype", FINAL: "Module 8\nfinal"}
COLOURS = {BASE: "#b0424c", PROTO: "#8a6d3b", FINAL: "#2f6f8f"}


def verdict_rate(frame):
    scored = frame[frame.verdict_correct.isin(["yes", "no"])]
    return (scored.verdict_correct == "yes").mean() if len(scored) else float("nan")


def refusal_rate(frame):
    probes = frame[frame.expected_verdict == "Not enough information"]
    if not len(probes):
        return float("nan")
    return (probes.verdict_produced == "Not enough information").mean()


def main() -> None:
    evaluation = pd.read_csv(RESULTS / "evaluation_scores.csv")
    n_cases = evaluation.test_id.nunique()
    per = {c: evaluation[evaluation.system_version == c] for c in (BASE, PROTO, FINAL)}

    metrics = {
        "Retrieval hit rate @k": lambda f: f.retrieval_hit.dropna().mean(),
        "Citation validity": lambda f: f.citation_validity.dropna().mean(),
        "Citation coverage": lambda f: f.citation_coverage.dropna().mean(),
        "Verdict correct vs key": verdict_rate,
        "Refusal on unanswerable probes": refusal_rate,
        "Groundedness (judge 1-5)": lambda f: f.groundedness.dropna().mean() / 5,
        "Completeness (judge 1-5)": lambda f: f.completeness.dropna().mean() / 5,
        "Format adherence": lambda f: f.format_adherence.mean(),
    }
    table = pd.DataFrame(
        {LABELS[c].replace("\n", " "): {name: fn(per[c]) for name, fn in metrics.items()}
         for c in (BASE, PROTO, FINAL)}
    ).round(3)

    # ---------------- improvement_comparison.csv ----------------
    proto_col, final_col = LABELS[PROTO].replace("\n", " "), LABELS[FINAL].replace("\n", " ")
    rows = []
    for metric in table.index:
        before, after = table.loc[metric, proto_col], table.loc[metric, final_col]
        delta = round(after - before, 3)
        rows.append({
            "area": metric,
            "module7_prototype": before,
            "module8_final": after,
            "change": delta,
            "direction": "improved" if delta > 0.001 else ("regressed" if delta < -0.001 else "unchanged"),
            "evidence": f"results/evaluation_scores.csv (same {n_cases} cases, both conditions)",
        })

    qualitative = [
        ("Verdict/evidence contradiction (T08)",
         "Card misread the warranty exclusion and answered 'In scope'",
         "Evidence Direction field forces a stated direction before the verdict; T08 now correct",
         "results/generated_outputs.csv, prompts/improved_rag_prompt_template.txt"),
        ("Verdict vocabulary",
         "4 values; 6 test cases had an answer key of 'N/A (informational)' that the card format could not express",
         "5 values including 'Informational'; every answer key is now expressible and scoreable",
         "src/rag_pipeline.py::VALID_VERDICTS_V2, data/test_cases.csv"),
        ("Compound requests",
         "One verdict per card; T16 collapsed a warranty defect and a new feature together",
         "Request Parts field and per-part verdicts",
         "results/generated_outputs.csv (all_verdicts column)"),
        ("Retrieval",
         "Fixed k=3 for every question",
         "Adaptive k: 3 by default, 5 for multi-part questions; ablation measured",
         "results/topk_ablation.csv"),
        ("Test coverage",
         "17 cases; 'In scope' and 'Goodwill adjustment' never appeared as expected verdicts",
         "24 cases; all five verdicts covered; 3 unanswerable probes instead of 2",
         "data/test_cases.csv"),
        ("Citation metric",
         "LLM-judged citation accuracy — scale collapsed, judge degenerated on some cases",
         "Deterministic citation validity plus citation coverage; no model involved",
         "src/evaluation.py"),
        ("Consistency checking",
         "None",
         "Heuristic detector flags a card claiming coverage while quoting an exclusion (false positives measured, see progress notes)",
         "src/rag_pipeline.py::detect_contradiction"),
        ("Usability",
         "Notebook and CSVs only",
         "Streamlit app: question box, verdict badges, retrieved sources, limitation warning, downloadable card",
         "app/streamlit_app.py"),
        ("Fine-tuning readiness",
         "Decision argued in prose only",
         "8 instruction-style JSONL examples covering all five verdicts, plus the decision table",
         "data/training_examples.jsonl, docs/rag_vs_finetuning_decision.md"),
    ]
    for area, before, after, evidence in qualitative:
        rows.append({"area": area, "module7_prototype": before, "module8_final": after,
                     "change": "", "direction": "improved", "evidence": evidence})

    improvement = pd.DataFrame(rows)
    improvement.to_csv(RESULTS / "improvement_comparison.csv", index=False)

    # ---------------- benchmark_results.csv ----------------
    benchmark = evaluation.groupby("system_version").agg(
        tests=("test_id", "nunique"),
        mean_response_seconds=("response_time_seconds", "mean"),
        median_response_seconds=("response_time_seconds", "median"),
        max_response_seconds=("response_time_seconds", "max"),
        mean_tokens_per_second=("tokens_per_second", "mean"),
        mean_completion_tokens=("completion_tokens", "mean"),
    ).round(2)
    benchmark.to_csv(RESULTS / "benchmark_results.csv")

    # ---------------- evaluation chart ----------------
    show = ["Retrieval hit rate @k", "Citation validity", "Citation coverage",
            "Verdict correct vs key", "Refusal on unanswerable probes", "Groundedness (judge 1-5)",
            "Completeness (judge 1-5)", "Format adherence"]
    fig, ax = plt.subplots(figsize=(15, 5.6))
    x = range(len(show))
    width = 0.27
    for offset, condition in ((-width, BASE), (0, PROTO), (width, FINAL)):
        values = [table.loc[m, LABELS[condition].replace("\n", " ")] for m in show]
        ax.bar([i + offset for i in x], values, width,
               label=LABELS[condition].replace("\n", " "), color=COLOURS[condition])
        for i, v in enumerate(values):
            if pd.notna(v):
                ax.text(i + offset, v + 0.02, f"{v:.2f}", ha="center", fontsize=7.4)
    ax.set_xticks(list(x))
    ax.set_xticklabels([m.replace(" (judge 1-5)", "\n(judge, scaled)").replace(" @k", "\n@k")
                        .replace("Refusal on unanswerable probes", "Refusal on\nunanswerable probes")
                        .replace("Verdict correct vs key", "Verdict correct\nvs key")
                        .replace("Citation validity", "Citation\nvalidity")
                        .replace("Citation coverage", "Citation\ncoverage")
                        .replace("Format adherence", "Format\nadherence") for m in show],
                       fontsize=8.6)
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("score (judge scores scaled to 0–1)")
    ax.set_title(f"Evaluation across {n_cases} test cases — baseline, Module 7 prototype, Module 8 final",
                 fontsize=12.5, fontweight="bold")
    ax.legend(frameon=False, ncol=3, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig(IMAGES / "evaluation_chart.png", dpi=150)
    plt.close()

    # ---------------- improvement chart ----------------
    numeric = improvement[improvement.change != ""].copy()
    numeric["change"] = numeric["change"].astype(float)
    numeric = numeric.sort_values("change")
    fig, ax = plt.subplots(figsize=(11, 5.4))
    colours = ["#b0424c" if c < -0.001 else ("#9aa3ad" if abs(c) <= 0.001 else "#2f6f8f")
               for c in numeric.change]
    ax.barh(numeric.area, numeric.change, color=colours)
    for y, (value, before, after) in enumerate(zip(numeric.change, numeric.module7_prototype,
                                                   numeric.module8_final)):
        ax.text(value + (0.012 if value >= 0 else -0.012), y,
                f"{float(before):.2f} → {float(after):.2f}",
                va="center", ha="left" if value >= 0 else "right", fontsize=8.4)
    ax.axvline(0, color="#1d2530", linewidth=1)
    ax.set_xlabel(f"change from Module 7 prototype to Module 8 final (same {n_cases} cases)")
    ax.set_title("Improvement from prototype — measured, including where it regressed",
                 fontsize=12.5, fontweight="bold")
    ax.set_xlim(numeric.change.min() - 0.22, numeric.change.max() + 0.22)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig(IMAGES / "improvement_chart.png", dpi=150)
    plt.close()

    print(table.to_string())
    print("\nimprovement (numeric rows):")
    print(improvement[improvement.change != ""][
        ["area", "module7_prototype", "module8_final", "change", "direction"]].to_string(index=False))
    print("\nwrote improvement_comparison.csv, benchmark_results.csv, "
          "evaluation_chart.png, improvement_chart.png")


if __name__ == "__main__":
    main()
