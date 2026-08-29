# Methodology

*Draft final-article section — MAI 600 Module 7. Follows the Introduction, Background, and
Data Description drafted in Module 6 (`docs/module6_carryover/`).*

## Approach

This project uses a **hybrid SLM + RAG approach** — a small language model served locally,
answering only from policy passages retrieved at question time — to solve a recurring problem
in web agency delivery: deciding whether a client request falls inside the signed scope, can
be absorbed as a goodwill adjustment, or must become a paid change request.

The approach follows from the task shape. The answer depends on documents that change, and it
must be defensible to a client, so the system has to cite evidence rather than assert a
conclusion. Retrieval supplies that evidence and lets a policy update take effect by
re-indexing rather than retraining. Local serving follows from the material: in production
this system reads contracts, rates, and margins, which many agencies cannot send to a hosted
API.

## Data collection

The corpus is nine self-created fictional policy documents for an invented agency, "Northline
Web Studio": a master services agreement extract, a change request policy, a retainer and
support SLA, a rate card and estimating guide, a discovery and brief checklist, a QA and
accessibility standard, a hosting and maintenance policy, a handover and warranty policy, and
a client communication and escalation guide.

Every rate, threshold, tier, and target is invented for classroom use. The corpus contains no
real client, employee, contract, credential, or employer-sensitive information, and each file
carries a fictional-data banner so it cannot be mistaken for real policy. Full documentation:
`data/data_description.md`.

## Preprocessing

1. Strip the fictional-data banner and the H1 title from each document.
2. Split on `##` headings. One section becomes one retrieval unit, because in this corpus a
   heading almost always contains one complete, self-sufficient rule — and citation accuracy
   depends on the retrieved passage containing the whole rule rather than half of it.
3. Normalize whitespace and drop empty sections. Result: **73 sections, 4,283 words**.
4. Chunk at a 120-word window with 30-word overlap. Because sections average 59 words, only
   the longest section split, giving **74 chunks**.
5. Attach `source_document` and `section` metadata to every chunk, forming the citation key
   `document::section::n`.
6. Embed and L2-normalize, so inner-product search equals cosine similarity.

## Prompting strategy

Both conditions use the same output contract: a six-field **Scope Review Card** (Client
Request, Scope Verdict, Supporting Policy Evidence, Handling Path, Missing Information, Source
Citation). The retrieval prompt adds four rules: use only the retrieved context; if the
context does not decide the question, return "Not enough information"; cite every factual
claim with `[n]`; be concise. Temperature is 0.2 in both conditions.

Fixing the output contract across conditions is deliberate. It means format adherence cannot
explain any difference between them, isolating the contribution of retrieval.

## RAG pipeline

Question → embed → FAISS `IndexFlatIP` search over 74 normalized chunk vectors → top-k = 3
passages → prompt assembly with numbered context blocks → local SLM → Scope Review Card with
`[n]` citations → human project manager review. Exact search is used because a
74-chunk corpus is far too small to need an approximate index.

## Fine-tuning workflow

None. Fine-tuning was evaluated and deliberately not used at this stage. The reasoning, with
the measured evidence behind it, is in `rag_vs_finetuning_decision.md`: format adherence is
already 100% from prompting alone, so the problem fine-tuning solves is not a problem this
system has, and fine-tuning cannot supply facts that change whenever a rate card is revised.

## Local model serving

| Item | Value |
|---|---|
| Runtime | LM Studio, OpenAI-compatible local server |
| Generation model | `ministral-3-3b` (3B parameters) |
| Embedding model | `text-embedding-nomic-embed-text-v1.5` (768 dimensions) |
| Startup | `lms server start` → `http://localhost:1234` |
| Prompt method | `requests.post()` to `/v1/chat/completions` and `/v1/embeddings` |
| Hardware | Apple M5 Pro laptop, 24 GB unified memory |

No hosted API is called at any stage. To keep the notebook runnable in Google Colab or on AU
lab hardware, backends resolve at run time: embeddings fall back from LM Studio to
`sentence-transformers` to TF-IDF, and generation falls back from LM Studio to Ollama to a
deterministic extractive template that is explicitly labelled as not a language model.

## Tools and libraries

Python 3.9, pandas, NumPy, FAISS (`faiss-cpu`), Matplotlib, requests, scikit-learn and
`sentence-transformers` for fallback embeddings. No RAG framework was used: the pipeline is
roughly 400 lines of direct code, and LangChain or LlamaIndex would add dependency weight
without benefit at this size. Claude Code (Claude Opus) assisted with the corpus, code, and
documentation, as disclosed in `ai_usage_disclosure.md`.

## Evaluation method

The system was tested on **17 test cases** covering scope questions, policy lookups, support
and warranty scenarios, pricing questions, and two deliberately unanswerable probes. Fourteen
carry over from the Module 6 proposal; three were added for this milestone to probe
multi-document questions and a compound request requiring two verdicts. Each case has an
answer key: the documents containing the governing rule, the expected verdict where one
applies, and the facts a correct answer must contain.

Every case was run in two conditions — **baseline** (same model, same card prompt, no
retrieval) and **SLM + RAG** — producing 34 scored cards.

Seven measures were recorded. Four are deterministic: retrieval hit rate at k=3 and k=5,
citation validity (whether each `[n]` marker points at a context slot that was actually
supplied), format adherence, and verdict correctness. Verdict correctness is deterministic
because each card's Scope Verdict is normalized to a controlled vocabulary, making the
comparison against the answer key a string match rather than a judgement — an earlier version
delegated this to the LLM judge, which produced inconsistent results on cases where no verdict
applies. Three measures are scored 1–5 by an automated LLM judge (`google/gemma-4-12b`,
temperature 0, strict JSON schema) against the answer key: citation accuracy, groundedness, and
completeness. Response time and tokens per second come from the API response.

The judge is a different model family and roughly four times the size of the system under
test, which reduces the self-preference bias that appears when a model grades its own output.
Its scores are nonetheless **automated, not human**, and are labelled as such throughout. Two
judge defects were found and are reported in the results rather than hidden: an initial rubric
that collapsed the citation-accuracy scale, and occasional degeneration into repetition loops.
Cases where the judge is most likely to be wrong are exported to a human spot-check queue,
scored by hand, and agreement with the judge is then computed mechanically: 18 of 21 scored
cells matched exactly (86%), with no dimension in any case differing by more than one point.

## Reproducing the experiment

```
lms server start
pip3 install -r requirements.txt
python3 src/run_module7.py          # full run: retrieve, generate, judge, score
python3 src/run_module7.py --judge-only   # re-score without regenerating
```
