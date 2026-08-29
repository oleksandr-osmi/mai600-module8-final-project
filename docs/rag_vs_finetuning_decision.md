# RAG vs Fine-Tuning — Decision Table

The Module 7 high-code track invites a comparison between RAG and fine-tuning. This project
uses **RAG only**, and this document records why, against the measured evidence rather than a
general preference. The Module 6 proposal predicted this conclusion; Module 7 tested it.

## The decision

| Dimension | What fine-tuning would give | What this project measured | Verdict |
|---|---|---|---|
| **Output format consistency** | The classic reason to fine-tune: teach a repeated output shape | Format adherence to the six-field card is **100% in both conditions**, from prompting alone (34/34 answers) | Fine-tuning would improve a metric already at ceiling |
| **Factual grounding** | Nothing. A fine-tuned model still answers from weights | Baseline (weights only) fabricated policy identifiers and URLs; citation validity **0%**. With retrieval, **100%** | Only retrieval addresses the actual failure |
| **Knowledge freshness** | Requires retraining whenever a rate card, SLA tier, or standard changes | Re-indexing the corpus takes seconds; a policy edit is live immediately | Retrieval wins decisively for a corpus that changes |
| **Evidence for the client** | Cannot cite; the knowledge is in the weights | Every RAG answer cites a retrieved chunk that a PM can open and check | The citation *is* the product here |
| **Reasoning over evidence** | Could plausibly help: teach the model to apply a retrieved rule to a verdict consistently | T08 quoted the right exclusion and returned the opposite verdict; T16 reached the right verdict by wrong reasoning | **The one place fine-tuning might genuinely help** |
| **Cost and data requirements** | Needs a clean, labelled instruction dataset; this corpus has 17 test cases, nowhere near enough | Building a training set means hand-writing hundreds of correct cards — the expensive part is the labels, not the training | Not affordable at this stage |
| **Privacy** | Neutral: both run locally | Both approaches use LM Studio on the author's laptop | No difference |

## Conclusion

Fine-tuning solves format and style problems. This system does not have a format problem — it
has a **grounding problem** (solved by retrieval, measured) and an emerging **reasoning
problem** (not solved by either, and now the top priority for the final submission).

Running the instructor's `sshleifer/tiny-gpt2` LoRA demonstration would have produced an
adapter checkpoint, but a 10-step run on a toy model would say nothing about whether
fine-tuning helps this task. Reporting a checkpoint as evidence of a design decision it cannot
support would be worse than not running it.

## When this decision would be revisited

Fine-tuning becomes worth testing if, after the verdict/evidence consistency fix, the system
still contradicts its own retrieved evidence. That would be a task-behaviour problem — exactly
what fine-tuning addresses — rather than a knowledge problem. The experiment would be:

1. Hand-label 150–300 Scope Review Cards against the corpus, with correct verdict/evidence pairs.
2. Train a LoRA adapter on a small instruction-tuned model (1B–3B) that fits in 24 GB.
3. Compare base + RAG against adapter + RAG on the same 17-plus test cases, measuring verdict
   correctness and the verdict/evidence contradiction rate specifically.
4. Keep retrieval in both arms. The question is never RAG *or* fine-tuning here — it is
   whether fine-tuning adds anything **on top of** retrieval.
