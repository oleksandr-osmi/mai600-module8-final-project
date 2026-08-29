"""
Module 8 capstone experiment.

Runs the same 24 test cases through three conditions so the assignment's two required
comparisons both come out of one run:

    baseline_no_rag   no retrieval, Module 7 card prompt   -> the baseline comparison
    module7_rag       retrieval k=3, Module 7 card prompt  -> the prototype
    module8_rag       adaptive k, Module 8 card prompt     -> the final system

A fourth pass repeats the Module 8 prompt at fixed k=3 on the cases where adaptive retrieval
chose k=5, isolating the effect of the retrieval change from the effect of the prompt change.

Phase 1 retrieve, phase 2 generate, phase 3 judge, phase 4 score and write.
Generation and judging are separate phases so the runtime holds one model at a time.

Usage:  python3 src/run_module8.py [--judge-only]
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from evaluation import (  # noqa: E402
    citation_coverage,
    citation_validity,
    retrieval_hit,
    summarize_condition,
    verdict_correct,
)
from judge import JUDGE_MODEL, NO_CONTEXT_BLOCK, judge_answer  # noqa: E402
from rag_pipeline import (  # noqa: E402
    EMBEDDING_MODEL,
    GENERATION_MODEL,
    adaptive_top_k,
    backend_report,
    build_baseline_prompt,
    build_index,
    build_rag_prompt,
    build_rag_prompt_v2,
    chunk_sections,
    detect_contradiction,
    detect_backends,
    embed_texts,
    extract_verdict,
    extract_verdicts_v2,
    fit_tfidf,
    format_adherence,
    format_adherence_v2,
    generate,
    load_sections,
    primary_verdict_v2,
    retrieve,
)
from test_cases import as_dataframe  # noqa: E402

DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)

CONDITIONS = {
    "baseline_no_rag": dict(retrieval=False, prompt="v1", k=0),
    "module7_rag": dict(retrieval=True, prompt="v1", k=3),
    "module8_rag": dict(retrieval=True, prompt="v2", k="adaptive"),
    "module8_rag_k3": dict(retrieval=True, prompt="v2", k=3, ablation=True),
}


def context_block(top: pd.DataFrame) -> str:
    return "\n\n".join(
        f"[{i + 1}] {row['source_document']} — {row['section']}\n{row['chunk_text']}"
        for i, (_, row) in enumerate(top.iterrows())
    )


def run_generation():
    print("backends:")
    print(backend_report())
    backends = detect_backends()

    sections = load_sections(DATA_DIR / "agency_docs")
    sections.to_csv(DATA_DIR / "sample_data.csv", index=False)
    chunks = chunk_sections(sections, chunk_size=120, overlap=30)
    chunks.to_csv(DATA_DIR / "rag_chunks.csv", index=False)

    tests = as_dataframe()
    tests["adaptive_k"] = [adaptive_top_k(q) for q in tests.question]
    tests.to_csv(DATA_DIR / "test_cases.csv", index=False)
    print(f"\ncorpus: {sections.source_document.nunique()} docs, {len(sections)} sections, "
          f"{len(chunks)} chunks | tests: {len(tests)} "
          f"({(tests.adaptive_k == 5).sum()} routed to k=5)")

    if backends["embedding"] == "tfidf":
        fit_tfidf(chunks["chunk_text"].tolist())
    embeddings = embed_texts(chunks["chunk_text"].tolist())
    index = build_index(embeddings)
    print(f"index: {index.ntotal} vectors, dim {embeddings.shape[1]}")

    # ---- phase 1: retrieval (once per test, top-5; conditions slice it) ----
    retrieved, retrieval_rows = {}, []
    for _, test in tests.iterrows():
        top5 = retrieve(test["question"], index, chunks, top_k=5)
        retrieved[test["test_id"]] = top5
        for _, chunk in top5.iterrows():
            retrieval_rows.append({
                "test_id": test["test_id"], "rank": chunk["rank"],
                "similarity_score": chunk["similarity_score"], "chunk_id": chunk["chunk_id"],
                "source_document": chunk["source_document"], "section": chunk["section"],
                "chunk_text": chunk["chunk_text"],
            })
    pd.DataFrame(retrieval_rows).to_csv(RESULTS_DIR / "retrieved_chunks.csv", index=False)

    # ---- phase 2: generation ----
    print("\nphase 2 — generation")
    rows = []
    for _, test in tests.iterrows():
        tid = test["test_id"]
        for condition, config in CONDITIONS.items():
            if config.get("ablation") and test["adaptive_k"] != 5:
                continue  # the ablation only matters where adaptive retrieval changed k

            k = 0
            if config["retrieval"]:
                k = test["adaptive_k"] if config["k"] == "adaptive" else config["k"]
            top = retrieved[tid].head(k).reset_index(drop=True) if k else None

            if not config["retrieval"]:
                prompt = build_baseline_prompt(test["question"])
            elif config["prompt"] == "v1":
                prompt = build_rag_prompt(test["question"], top)
            else:
                prompt = build_rag_prompt_v2(test["question"], top)

            result = generate(prompt, retrieved_df=top)
            is_v2 = config["prompt"] == "v2"
            rows.append({
                "test_id": tid,
                "input_type": test["input_type"],
                "origin": test["origin"],
                "system_version": condition,
                "prompt_version": config["prompt"],
                "top_k": k,
                "question": test["question"],
                "answer_text": result.text,
                "verdict_produced": primary_verdict_v2(result.text) if is_v2 else extract_verdict(result.text),
                "all_verdicts": " | ".join(extract_verdicts_v2(result.text)) if is_v2 else "",
                "retrieved_chunk_ids": " | ".join(top["chunk_id"]) if k else "",
                "retrieved_sources": " | ".join(top["source_document"]) if k else "",
                "backend": result.backend,
                "model": result.model,
                "response_time_seconds": result.seconds,
                "completion_tokens": result.completion_tokens,
                "tokens_per_second": result.tokens_per_second,
                "format_adherence": format_adherence_v2(result.text) if is_v2 else format_adherence(result.text),
                "contradiction_flag": detect_contradiction(result.text),
            })
            print(f"  {tid} {condition:16s} k={k} {result.seconds:5.2f}s "
                  f"verdict={rows[-1]['verdict_produced']}")

    generated = pd.DataFrame(rows)
    generated.to_csv(RESULTS_DIR / "generated_outputs.csv", index=False)
    return tests, generated, retrieved


def load_prior_run():
    print("judge-only mode — reloading generation output")
    tests = as_dataframe()
    tests["adaptive_k"] = [adaptive_top_k(q) for q in tests.question]
    generated = pd.read_csv(RESULTS_DIR / "generated_outputs.csv").fillna("")
    chunks = pd.read_csv(RESULTS_DIR / "retrieved_chunks.csv")
    retrieved = {tid: g.sort_values("rank").reset_index(drop=True)
                 for tid, g in chunks.groupby("test_id")}
    return tests, generated, retrieved


def main(judge_only: bool = False) -> None:
    tests, generated, retrieved = load_prior_run() if judge_only else run_generation()
    keyed = tests.set_index("test_id")

    # ---- phase 3: judge the two dimensions that need reading comprehension ----
    print(f"\nphase 3 — judging with {JUDGE_MODEL} (groundedness + completeness only)")
    judged = []
    for row in generated.itertuples():
        test = keyed.loc[row.test_id]
        k = int(row.top_k)
        block = context_block(retrieved[row.test_id].head(k)) if k else NO_CONTEXT_BLOCK
        verdict = judge_answer(
            question=test["question"],
            expected_verdict=test["expected_verdict"],
            expected_answer_notes=test["expected_answer_notes"],
            context_block=block,
            candidate_answer=row.answer_text,
        )
        judged.append({
            "test_id": row.test_id, "system_version": row.system_version,
            "groundedness": verdict.groundedness, "completeness": verdict.completeness,
            "judge_unsupported_claims": verdict.unsupported_claims,
            "judge_justification": verdict.justification,
            "judge_model": verdict.judge_model, "judge_parse_ok": verdict.parse_ok,
        })
        print(f"  {row.test_id} {row.system_version:16s} "
              f"ground={verdict.groundedness} complete={verdict.completeness}")
    judge_df = pd.DataFrame(judged)
    judge_df.to_csv(RESULTS_DIR / "judge_scores_raw.csv", index=False)

    # ---- phase 4: deterministic scoring + tables ----
    merged = generated.merge(judge_df, on=["test_id", "system_version"])
    merged = merged.merge(
        tests[["test_id", "expected_sources", "expected_verdict", "answerable_from_corpus"]],
        on="test_id",
    )
    merged["retrieval_hit"] = [
        retrieval_hit(r.expected_sources, str(r.retrieved_sources).split(" | "), int(r.top_k))
        if int(r.top_k) else None
        for r in merged.itertuples()
    ]
    merged["citation_validity"] = [
        citation_validity(r.answer_text, int(r.top_k)) for r in merged.itertuples()
    ]
    merged["citation_coverage"] = [citation_coverage(r.answer_text) for r in merged.itertuples()]
    merged["verdict_correct"] = [
        verdict_correct(r.expected_verdict, r.verdict_produced) for r in merged.itertuples()
    ]
    merged["scoring_method"] = "deterministic + automated_llm_judge (groundedness, completeness)"
    merged.to_csv(RESULTS_DIR / "evaluation_scores.csv", index=False)

    main_conditions = ["baseline_no_rag", "module7_rag", "module8_rag"]
    summary = pd.DataFrame({
        condition: summarize_condition(merged[merged.system_version == condition])
        for condition in main_conditions
    }).T
    summary.index.name = "system_version"
    summary.to_csv(RESULTS_DIR / "condition_summary.csv")

    # top-k ablation on the subset adaptive retrieval routed to k=5
    ablation_ids = merged[merged.system_version == "module8_rag_k3"].test_id.unique()
    if len(ablation_ids):
        ablation = pd.DataFrame({
            label: summarize_condition(
                merged[(merged.system_version == condition) & (merged.test_id.isin(ablation_ids))]
            )
            for label, condition in [("module8_prompt_k3", "module8_rag_k3"),
                                     ("module8_prompt_k5", "module8_rag")]
        }).T
        ablation.index.name = "condition"
        ablation.to_csv(RESULTS_DIR / "topk_ablation.csv")
        print(f"\ntop-k ablation on {len(ablation_ids)} cases:")
        print(ablation[["retrieval_hit_at_k", "completeness", "groundedness",
                        "verdict_correct_rate", "mean_completion_tokens"]].to_string())

    print("\n" + summary[["retrieval_hit_at_k", "citation_validity", "citation_coverage",
                          "verdict_correct_rate", "contradictions", "groundedness",
                          "completeness", "mean_response_seconds"]].to_string())
    print("\ncontradiction flags:")
    for condition in main_conditions:
        flagged = merged[(merged.system_version == condition) & merged.contradiction_flag]
        print(f"  {condition:16s} {len(flagged)}  {', '.join(flagged.test_id) or '-'}")
    print("\nwrote:", ", ".join(sorted(p.name for p in RESULTS_DIR.glob("*.csv"))))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--judge-only", action="store_true")
    main(judge_only=parser.parse_args().judge_only)
