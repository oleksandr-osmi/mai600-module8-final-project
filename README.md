# Local RAG Assistant for Web Agency Scope and Change-Request Review

**MAI 600: Natural Language Processing — Capstone**
**Author:** Oleksandr Osmichenko · Atlantis University · Instructor: Ivan Suarez
**System type:** Hybrid — locally served small language model + retrieval-augmented generation

![System architecture](images/system_architecture.png)

---

## Project overview

A project manager at a web agency is asked, mid-call, whether a client request is included in
the signed scope. The answer exists — spread across a master services agreement, a change
request policy, a retainer SLA, a rate card, a QA standard and a warranty policy — but it has
to be found while the client waits.

This system takes that question, retrieves the governing policy sections from the agency's own
document library, and returns a cited **Scope Review Card**: a verdict, the direction of the
evidence, the supporting rule, the handling path, what information is missing, and the sources.
A human project manager reviews the card before anything reaches the client.

## The problem being solved

Scope decisions are money decisions. Absorbing work that should have been a change request
erodes margin quietly; refusing work the contract already covers damages the relationship. Two
project managers at the same agency routinely answer the same question differently, and the
knowledge that resolves it sits with two or three senior people rather than in a process.

## System type

**Hybrid: local SLM + RAG.** Retrieval supplies the facts, which change whenever a policy is
revised; the local model writes the structured card; every claim carries a citation a human can
check. Fine-tuning was evaluated and deliberately not used — see
`docs/rag_vs_finetuning_decision.md`.

## Tools used

| Component | Choice |
|---|---|
| Runtime | LM Studio, OpenAI-compatible local server on `http://localhost:1234` |
| Generation model | `ministral-3-3b` (3B parameters) |
| Embedding model | `text-embedding-nomic-embed-text-v1.5` (768 dimensions) |
| Evaluation judge | `google/gemma-4-12b` — different model family, ~4× the size |
| Vector search | FAISS `IndexFlatIP` over 74 normalized chunk vectors |
| Interface | Streamlit |
| Hardware | Apple M5 Pro laptop, 24 GB unified memory |

No hosted API is called at any stage of this project.

---

## Setup instructions

**1. Start the local runtime.** In LM Studio, make `ministral-3-3b`,
`text-embedding-nomic-embed-text-v1.5` and `google/gemma-4-12b` available, then:

```bash
lms server start
```

**2. Install dependencies.**

```bash
pip3 install -r requirements.txt
```

## How to run

**The notebook** — the eight-module walkthrough, executed with outputs retained:

```bash
jupyter notebook notebooks/final_project_notebook.ipynb
```

**The full experiment** — 26 test cases × 3 conditions plus a top-k ablation (~25 minutes):

```bash
python3 src/run_module8.py
```

**Re-score without regenerating** — useful when iterating on the judge:

```bash
python3 src/run_module8.py --judge-only
```

**Rebuild the improvement tables and charts:**

```bash
python3 src/make_improvement_report.py
```

**The app:**

```bash
streamlit run app/streamlit_app.py
```

![Streamlit app](images/streamlit_app_screenshot.png)

### Running without LM Studio (Colab or AU lab)

Every stage resolves its backend at run time, so nothing errors out when no local server is
present:

| Stage | Preferred | Fallback 1 | Fallback 2 |
|---|---|---|---|
| Embeddings | LM Studio | `sentence-transformers` | TF-IDF (scikit-learn) |
| Generation | LM Studio | Ollama | extractive template |

The extractive template is **not a language model** — it is a deterministic card builder so the
notebook still produces output and metrics. Results it produces are labelled
`extractive_fallback` and never mixed with model results.

---

## Dataset

Nine **self-created fictional** policy documents for an invented agency, "Northline Web
Studio": a master services agreement extract, change request policy, retainer and support SLA,
rate card and estimating guide, discovery checklist, QA and accessibility standard, hosting and
maintenance policy, handover and warranty policy, and a communication and escalation guide.

- **73 sections → 74 retrieval chunks → 4,283 words (~5,600 tokens)**
- One row of `data/sample_data.csv` = one `##` section, which in this corpus is almost always
  one complete rule
- Every rate, threshold and tier is invented for classroom use. No real client, employee,
  contract, credential or employer-sensitive information appears anywhere, and each file keeps
  a fictional-data banner
- Full documentation: `data/data_description.md`

**Evaluation set:** 26 test cases with an answer key (`data/test_cases.csv`) — scope questions,
policy lookups, support and warranty scenarios, pricing questions, compound requests, and five
deliberately unanswerable probes. Two probes (T25, T26) were written *after* the refusal fix and
played no part in designing it, giving a held-out check.

---

## Evaluation method

Each test case runs through three conditions so both required comparisons come from one run:

| Condition | What it is |
|---|---|
| `baseline_no_rag` | Same model, same card contract, **no retrieval** — the baseline |
| `module7_rag` | The Module 7 prototype: k=3, v1 prompt |
| `module8_rag` | The final system: adaptive k, v2.2 prompt |

Eight measures. Six are **deterministic** (no model involved): retrieval hit rate, citation
validity, citation coverage, verdict correctness against the answer key, contradiction flags,
and format adherence. Two are scored 1–5 by an **automated LLM judge**: groundedness and
completeness. Latency and throughput come from the API response.

---

## Results summary

26 test cases × 3 conditions = **82 scored answers**.

| Metric | Baseline | Module 7 prototype | Module 8 final |
|---|---|---|---|
| Retrieval hit rate @k | — | 0.952 | 0.952 |
| Citation validity | **0.000** | 1.000 | 1.000 |
| Citation coverage | 0.406 | 0.729 | **0.900** |
| Verdict correct vs answer key | 9/26 (0.346) | 14/26 (0.538) | **18/26 (0.692)** |
| Groundedness (judge, 1–5) | 1.00 | 4.29 | **4.40** |
| Completeness (judge, 1–5) | 2.23 | 3.46 | **3.72** |
| Refusal on unanswerable probes | 0/5 | **4/5** | 2/5 |
| Mean response time | 4.23 s | 2.50 s | 3.72 s |

![Evaluation chart](images/evaluation_chart.png)

**The headline result is what retrieval prevents.** Without it the model invents policy —
fabricated identifiers, invented policy URLs, and confident answers to questions the corpus
cannot support. Citation validity is 0% in that condition not because citations are missing but
because 73% of baseline answers (19 of 26) carry citation markers pointing at sources that do
not exist.

**Improvement from the Module 7 prototype** is measured on the same 26 cases in the same run:

![Improvement chart](images/improvement_chart.png)

Verdict correctness rose from 54% to 69%, citation coverage from 0.73 to 0.90, completeness from
3.46 to 3.72. **Refusal on unanswerable probes regressed from 4/5 to 2/5** — reported, not
hidden, and explained below.

---

## Known limitations

1. **Refusal regressed.** Adding an `Informational` verdict fixed six test cases whose answer
   key no scope verdict could express, but gave the model an attractive alternative to "Not
   enough information" when a question is *phrased* as a policy lookup but unanswerable. Three
   prompt revisions did not fully resolve it. On the held-out probes the final system refuses
   1 of 2. This is a genuine trade-off between two design goals, not a bug that was tuned away.
2. **Three prompt iterations were driven by observed failures on the evaluation set**, which
   risks overfitting to it. The held-out probes are the mitigation; a larger held-out split is
   needed before any claim generalises.
3. **One answer key is too strict.** T14 asks whether the studio produces TV commercials; the
   rate card does exclude video production and quote it separately, so the model's answer is
   defensible and the key, not the model, is wrong. Found during evaluation and left uncorrected
   rather than adjusted after the fact.
4. **The contradiction detector is a heuristic** with measured false positives — it fires on
   compound answers and on informational lookups that legitimately describe exclusions. It flags
   cards for human attention; it is not a score.
5. **Small corpus, small model.** Nine documents, no per-client statements of work (which in
   practice override house policy), and a 3B model that reasons imperfectly about which
   retrieved rule governs.
6. **Groundedness and completeness are scored by a model**, with the judge's known failure modes
   documented in `docs/` and earlier runs preserved in `results/`.
7. **Not ready for unsupervised use.** Every card is a draft for a human project manager.

## AI usage disclosure

See `ai_usage_disclosure.md`. In summary: Claude Code assisted with the fictional corpus, the
pipeline code, the notebook and the documentation; LM Studio served every model; an LLM judge
produced the 1–5 scores and is labelled as automated throughout. All reported metrics were
re-read from the generated CSVs, and the failures above were found by reading outputs by hand.

---

## Repository layout

```
mai600-final-project/
├── README.md                        this file
├── final_article_APA.docx           the academic article
├── ai_usage_disclosure.md
├── requirements.txt
├── notebooks/final_project_notebook.ipynb    8-module walkthrough, executed
├── app/streamlit_app.py             user-facing prototype
├── data/
│   ├── agency_docs/                 9 fictional policy documents
│   ├── sample_data.csv              73 sections
│   ├── rag_chunks.csv               74 chunks
│   ├── test_cases.csv               26 cases + answer key
│   ├── training_examples.jsonl      fine-tuning readiness examples
│   └── data_description.md
├── prompts/                         baseline, Module 7, and improved templates
├── src/
│   ├── rag_pipeline.py              load → chunk → embed → index → retrieve → generate
│   ├── evaluation.py                deterministic metrics
│   ├── judge.py                     automated LLM-judge scoring
│   ├── test_cases.py                evaluation set + answer key
│   ├── run_module8.py               experiment driver
│   ├── make_improvement_report.py   improvement tables + charts
│   └── make_architecture_diagram.py
├── results/
│   ├── evaluation_scores.csv        82 scored answers
│   ├── generated_outputs.csv        every card produced
│   ├── condition_summary.csv        baseline vs prototype vs final
│   ├── improvement_comparison.csv   before/after evidence
│   ├── benchmark_results.csv        latency and throughput
│   ├── topk_ablation.csv            k=3 vs k=5
│   ├── retrieved_chunks.csv         top-5 retrieval per case
│   ├── judge_scores_raw.csv         judge output with justifications
│   ├── module7_baseline/            the Module 7 submission's results
│   ├── module8_promptv2_0_regression/  the refusal regression, kept as evidence
│   └── module8_promptv2_1/          the second iteration
├── images/                          architecture, charts, app screenshot, module figures
└── docs/                            article drafts and the RAG vs fine-tuning decision
```
